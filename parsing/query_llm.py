
import json
import logging
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from functools import lru_cache
import time
import math
from groq import Groq, RateLimitError
from config.settings import (
    DB_PATH,
    GROQ_API_KEY,
    GROQ_MODEL,
    PARSING_TEMPERATURE,
    PARSING_REASONING_EFFORT,
)

from prompts.parsing_prompt import SYSTEM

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
    recommendation_intent: bool = False
    critical_constraints: list[str] = field(default_factory=list)
    profile_updates: dict = field(default_factory=dict)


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



def expand_exclusions(raw: dict, allowed_ings: set) -> list[str]:

    excluded = set(raw.get("exclude_ingredients") or [])

    families = raw.get("exclude_families") or []

    for family in families:
        excluded.update(
            INGREDIENT_FAMILIES.get(family, set())
        )

    return sorted(excluded & allowed_ings)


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
            "exclude_families": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": list(INGREDIENT_FAMILIES.keys())
                }
            },
            "profile_updates": {
                "type": "object",
                "properties": {
                    key: {
                        "type": "array",
                        "items": {"type": "string"}
                    }
                    for key in (
                        "liked_ingredients",
                        "disliked_ingredients",
                        "favorite_categories",
                        "preferred_flavors",
                        "allergies",
                        "dietary_restrictions"
                    )
                }
            },
            "recommendation_intent": {"type": "boolean"},
            "critical_constraints": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": sorted(set(ings) | set(INGREDIENT_FAMILIES))
                }
            },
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


INGREDIENT_FAMILIES = {
    "cheese": {
        "cheese", "cheddar", "feta", "mozzarella",
        "parmesan", "pecorino", "ricotta", "swiss cheese"
    },
    "dairy": {
        "cheese", "cheddar", "feta", "mozzarella",
        "parmesan", "pecorino", "ricotta", "swiss cheese",
        "milk", "butter", "cream", "yogurt", "ice cream"
    },
    "nuts": {
        "nuts", "pine nuts"
    },
    "seafood": {
        "calamari", "cod", "fish", "haddock",
        "mussel", "scampi", "shrimp", "tuna"
    },
    "alcohol": {
        "beer", "white wine"
    }
}

def build_query(raw: dict) -> ParsedQuery:

    cats, ings = load_menu_vocab()
    allowed_ings = set(ings)

    exclude = expand_exclusions(raw, allowed_ings)
    critical = set()

    for value in raw.get("critical_constraints") or []:
        if value in INGREDIENT_FAMILIES:
            critical.update(INGREDIENT_FAMILIES[value])
        elif value in allowed_ings:
            critical.add(value)

    critical = sorted(critical & allowed_ings)

    # Apply newly declared persistent restrictions immediately
    exclude = sorted(set(exclude) | set(critical))

    include = [
        i for i in dict.fromkeys(
            raw.get("include_ingredients") or []
        )
        if i in allowed_ings and i not in exclude
    ]

    cmin = _num(raw.get("calories_min"))
    cmax = _num(raw.get("calories_max"))
    profile_updates = raw.get("profile_updates", {})

    if not isinstance(profile_updates, dict):
        profile_updates = {}

    profile_updates = {
        key: [
            value.strip().lower()
            for value in profile_updates.get(key, [])
            if isinstance(value, str) and value.strip()
        ]
        for key in (
            "liked_ingredients",
            "disliked_ingredients",
            "favorite_categories",
            "preferred_flavors",
            "allergies",
            "dietary_restrictions"
        )
        if isinstance(profile_updates.get(key), list)
    }
    q = ParsedQuery(
        semantic_text=(
            raw.get("semantic_text") or ""
        ).strip(),

        category=(
            raw.get("category")
            if raw.get("category") in cats
            else None
        ),

        price_min=_num(raw.get("price_min")),
        price_max=_num(raw.get("price_max")),
        profile_updates=profile_updates,
        calories_min=int(cmin) if cmin is not None else None,
        calories_max=int(cmax) if cmax is not None else None,
        recommendation_intent=raw.get("recommendation_intent") is True,
        include_ingredients=include,
        exclude_ingredients=exclude,
        critical_constraints=critical,
        popular_only=raw.get("popular_only") is True,

        order_by=(
            raw.get("order_by")
            if raw.get("order_by") in ("price", "calories")
            else None
        ),

        order_dir=(
            "desc"
            if raw.get("order_dir") == "desc"
            else "asc"
        ),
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
          "include_ingredients (list), exclude_ingredients (list), "
"exclude_families (list), critical_constraints (list), "
"popular_only (true/false), "
"recommendation_intent (true/false), "
          "profile_updates (object), "
          'order_by ("price", "calories" or null), order_dir ("asc" or "desc").'
    )

class QueryParsingError(Exception):
    pass

def parse_query(
            text: str,
            use_cache: bool = True,
            memory: dict | None = None
    ) -> ParsedQuery:

    text = (text or "").strip()

    if not text:
        return ParsedQuery()
    user_content = text

    if memory:
        use_cache = False

        user_content = json.dumps({
            "current_message": text,
            "conversation_summary": memory.get("summary", ""),
            "recent_history": memory.get("history", []),
            "critical_constraints": memory.get(
                "critical_constraints", []
            )
        }, ensure_ascii=False)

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
                        "content": user_content
                    }
                ],
                response_format={"type": "json_object"},
                reasoning_effort=PARSING_REASONING_EFFORT,
                temperature=PARSING_TEMPERATURE,
            )

            raw = json.loads(r.choices[0].message.content)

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
