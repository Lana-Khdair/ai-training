
import json
import logging
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from functools import lru_cache
import time
import math
from groq import Groq, RateLimitError
from config.settings import DB_PATH, GROQ_API_KEY, GROQ_MODEL

log = logging.getLogger(__name__)


# the result object
@dataclass
class ParsedQuery:
    semantic_text: str = ""
    category: str | None = None
    price_min: float | None = None
    price_max: float | None = None
    calories_min: int | None = None
    calories_max: int | None = None
    include_ingredients: list[str] = field(default_factory=list)   # must contain ALL
    exclude_ingredients: list[str] = field(default_factory=list)   # must contain NONE
    popular_only: bool = False
    order_by: str | None = None
    order_dir: str = "asc"


# read from your DB
@lru_cache(maxsize=1)
def load_menu_vocab():
    """(categories, ingredients) exactly as stored in the items table.
    Call load_menu_vocab.cache_clear() after the menu changes."""
    with closing(sqlite3.connect(DB_PATH)) as conn:
        rows = conn.execute("SELECT primary_category, ingredients FROM items WHERE active = 1").fetchall()
    cats, ings = set(), set()
    for cat, raw in rows:
        if cat:
            cats.add(cat)
        try:
            ings.update(str(x).strip() for x in json.loads(raw or "[]") if str(x).strip())
        except (json.JSONDecodeError, TypeError):
            pass
    return sorted(cats), sorted(ings)


# system prompt
SYSTEM = """
You are a multilingual restaurant menu query parser.

Your task is to convert natural language customer
requests into structured search queries.

Follow these steps internally before producing
the final JSON:

STEP 1: UNDERSTAND
Understand the customer's intent regardless of
language, dialect, mixed languages, or spelling errors.
Translate the meaning into English.

STEP 2: EXTRACT
Identify food concepts, preferences, categories,
ingredient requirements, ingredient exclusions,
price limits, calorie limits, and sorting preferences.

STEP 3: RESOLVE
Map the extracted concepts to the provided menu
vocabulary using semantic understanding.

For ingredient exclusions, evaluate each available
ingredient independently against the excluded concept.

STEP 4: VALIDATE
Check that all customer constraints are represented
correctly and that no relevant matching ingredients
have been omitted.

STEP 5: OUTPUT
Return only the final structured JSON.
You turn a customer's message into a structured search query for a restaurant menu.
The message may be English, Arabic (any dialect, e.g. Levantine), or a mix, and may contain typos
or Arabic-Indic digits. The menu is in English and prices are in USD.
- An unqualified number in a clear price-related expression
  ("under 15", "between 10 and 20") refers to the menu currency (USD).
- If the customer explicitly uses calories, cal, kcal, سعرات,
  or كالوري, interpret the number as calories.
- If the customer specifies a non-USD currency, do not convert
  or guess the price limit.
- If the meaning of a number is unclear, leave the limit null.

Fields:
- semantic_text: English words for the dish / taste / texture / cuisine wanted ("spicy cheesy", "sushi", "crunchy").
  Translate Arabic, fix typos. Do NOT include numbers, limits, excluded ingredients, or anything already
  captured by another field. Empty string if nothing is left.
  Never drop the dish word: if the customer names a dish (burger, pizza, sushi, ...) and you do not use
  category, that word MUST be in semantic_text.
- category: only if the customer asks for a whole menu category. Choose from the allowed list, else null.
- price_min / price_max: "under 15", "اقل من 15 دولار" -> price_max 15. "over 20" -> price_min 20.
- calories_min / calories_max: same, for numbers with calories / cal / kcal / سعرات / كالوري.
- A number with no clear unit, or in a non-USD currency (شيكل, shekel, ₪, JD): do NOT guess, leave the limit null.
- include_ingredients: ingredients the dish must contain ("with mozzarella", "بالجبنة").
  Choose ONLY from the allowed ingredient list.  Fix spelling mistakes in ingredient names before matching them to the allowed list (mushrom -> mushroom).
- exclude_ingredients:

  Return every allowed ingredient that satisfies
  the customer's exclusion concept.

  For each ingredient in the allowed vocabulary,
  determine whether it is:

  1. The excluded ingredient itself.
  2. A subtype or variety of the excluded concept.
  3. A known member of the excluded food family.

  Include the ingredient if any of these conditions
  is true.

  Apply this evaluation independently to every
  available ingredient.

  An exact match does not terminate the search.

  Do not confuse an ingredient with another
  ingredient merely because they are related
  or commonly served together.

  Return only matching values from the allowed
  ingredient vocabulary.
- popular_only: true for popular / best sellers / الأكثر طلبا.
- order_by: use it ONLY when the customer explicitly asks for an order: "cheapest" / الأرخص -> price, asc;
  "most expensive" -> price, desc; "low calorie" / "lightest" / خفيف -> calories, asc.
  Otherwise order_by is null. A price or calorie limit alone is NOT an order request.

Examples:
"spicy burger under 15 dollars" -> semantic_text "spicy burger", price_max 15, order_by null
"show me all desserts" -> category "Desserts", semantic_text ""
"cheepest pasta" -> category "Pasta", order_by price, order_dir asc
"pizza بدون زيتون" -> semantic_text "pizza", exclude_ingredients ["olive"]
"low calorie salad" -> semantic_text "salad", order_by calories, order_dir asc

Never invent constraints the customer did not state. When unsure, leave a field empty and keep the words in
semantic_text. If the message is not about food, leave everything empty."""

def build_schema() -> dict:
    """Plain JSON Schema of the answer we expect. Whatever LLM you use, give it this
    (as tool/function parameters or as the response format)."""
    cats, ings = load_menu_vocab()
    num = {"type": ["number", "null"]}
    return {
        "type": "object",
        "properties": {
            "semantic_text": {"type": "string"},
            "category": {"type": ["string", "null"], "enum": cats + [None]},
            "price_min": num, "price_max": num,
            "calories_min": num, "calories_max": num,
            "include_ingredients": {"type": "array", "items": {"type": "string", "enum": ings}},
            "exclude_ingredients": {"type": "array", "items": {"type": "string", "enum": ings}},
            "popular_only": {"type": "boolean"},
            "order_by": {"type": ["string", "null"], "enum": ["price", "calories", None]},
            "order_dir": {"type": "string", "enum": ["asc", "desc"]},
        },
        "required": ["semantic_text"],
    }


# turn the LLM's answer into a ParsedQuery
def _num(x):
    if x is None or isinstance(x, bool):
        return None

    try:
        value = float(x)

        if not math.isfinite(value) or value < 0:
            return None

        return value

    except (TypeError, ValueError):
        return None
def apply_default_order(q: ParsedQuery) -> ParsedQuery:
    """Only a limit, no text, no order asked -> closest to the limit first."""
    if not q.semantic_text and q.order_by is None:
        for field, lo, hi in (("price", q.price_min, q.price_max),
                              ("calories", q.calories_min, q.calories_max)):
            if lo is None and hi is None:
                continue
            q.order_by = field
            q.order_dir = "desc" if (hi is not None and lo is None) else "asc"   # only an upper limit -> descending
            break
    return q

def build_query(raw: dict) -> ParsedQuery:
    """`raw` = the LLM's answer, a dict shaped like build_schema()."""
    cats, ings = load_menu_vocab()               # cheap safety check, not parsing: keep only DB values
    allowed_ings = set(ings)
    exclude = [i for i in dict.fromkeys(raw.get("exclude_ingredients") or []) if i in allowed_ings]
    include = [i for i in dict.fromkeys(raw.get("include_ingredients") or [])
               if i in allowed_ings and i not in exclude]
    cmin, cmax = _num(raw.get("calories_min")), _num(raw.get("calories_max"))

    q = ParsedQuery(                              # <-- was: return ParsedQuery(
        semantic_text=(raw.get("semantic_text") or "").strip(),
        category=raw.get("category") if raw.get("category") in cats else None,
        price_min=_num(raw.get("price_min")),
        price_max=_num(raw.get("price_max")),
        calories_min=int(cmin) if cmin is not None else None,
        calories_max=int(cmax) if cmax is not None else None,
        include_ingredients=include,
        exclude_ingredients=exclude,
        popular_only=raw.get("popular_only") is True,
        order_by=raw.get("order_by") if raw.get("order_by") in ("price", "calories") else None,
        order_dir="desc" if raw.get("order_dir") == "desc" else "asc",
    )

    return apply_default_order(q)

_client = Groq(api_key=GROQ_API_KEY)
_cache: dict[tuple[str, str], ParsedQuery] = {}

@lru_cache(maxsize=1)
def _system_prompt() -> str:
    cats, ings = load_menu_vocab()
    return (
        SYSTEM
        + "\n\nAllowed categories: " + ", ".join(cats)
        + "\nAllowed ingredients: " + ", ".join(ings)
        + "\n\nReply with ONE JSON object and nothing else, using exactly these keys: "
          "semantic_text (string), category (string or null), "
          "price_min, price_max, calories_min, calories_max (number or null), "
          "include_ingredients (list), exclude_ingredients (list), popular_only (true/false), "
          'order_by ("price", "calories" or null), order_dir ("asc" or "desc").'
    )

class QueryParsingError(Exception):
    pass

def parse_query(
    text: str,
    use_cache: bool = True
) -> ParsedQuery:

    text = (text or "").strip()

    if not text:
        return ParsedQuery()

    cache_key = (GROQ_MODEL, text)

    if use_cache and cache_key in _cache:
        return _cache[cache_key]

    last_error = None

    for attempt in range(3):
        try:
            r = _client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": _system_prompt()
                    },
                    {
                        "role": "user",
                        "content": text
                    }
                ],
                response_format={"type": "json_object"},
                reasoning_effort="medium",
                temperature=0,
            )

            raw = json.loads(r.choices[0].message.content)

            print("\nRAW LLM RESPONSE:")
            print(json.dumps(raw, indent=4, ensure_ascii=False))

            q = build_query(raw)

            if not isinstance(raw, dict):
                raise ValueError("Expected a JSON object")

            if "semantic_text" not in raw:
                raise ValueError("Missing semantic_text")

            q = build_query(raw)

            log.info(
                "LLM tokens used: %s",
                r.usage.total_tokens
            )

            if use_cache:
                _cache[cache_key] = q

            return q

        except RateLimitError as e:
            last_error = e

            if attempt < 2:
                time.sleep(5 * (attempt + 1))

        except Exception as e:
            last_error = e
            log.exception("LLM parse failed")
            break

    raise QueryParsingError(
        f"Query parsing failed using {GROQ_MODEL}"
    ) from last_error
