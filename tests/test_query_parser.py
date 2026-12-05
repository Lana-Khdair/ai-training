
import sys
import json
import time
import logging
from pathlib import Path
from dataclasses import asdict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import GROQ_MODEL
from parsing.query_llm import (
    parse_query,
    load_menu_vocab,
    QueryParsingError
)

logging.basicConfig(level=logging.INFO)

QUERIES = [

    # Semantic understanding
    "Something spicy and crispy",
    "I want a juicy burger",

    # Category
    "Show me all desserts",

    # Price and calories
    "Burger under 15 dollars",
    "Something under 400 calories",

    # Ingredient inclusion
    "Pizza with mushrooms",

    # Specific ingredient exclusion
    "Burger without onions",

    # General ingredient exclusion
    "Salad without cheese",
    "Pasta without dairy",
    "Dessert without nuts",

    # Multiple constraints
    "Burger with cheese but no onions under 15 dollars",

    # Sorting
    "Cheapest pasta",
    "Most expensive steak",

    # Popularity
    "Most popular burgers",

    # Arabic
    "بدي برغر بدون بصل",
    "سلطة من غير جبنة",
    "وجبة صحية اقل من ٥٠٠ سعرة",

    # Mixed language
    "بدي spicy pizza under 15 dollars",

    # Spelling mistakes
    "piza with mushrom",

    # Unsupported currency
    "Pizza under 50 shekels",

    # Out-of-domain
    "What's the weather?",
]
categories, ingredients = load_menu_vocab()

print("MODEL:", GROQ_MODEL)
print("CATEGORIES:", categories)
print("INGREDIENTS:", ingredients)

for text in QUERIES:

    print("\n" + "=" * 60)
    print("QUERY:", text)

    start = time.perf_counter()

    try:
        result = parse_query(
            text,
            use_cache=False
        )

        elapsed = time.perf_counter() - start

        print(json.dumps(
            asdict(result),
            indent=4,
            ensure_ascii=False
        ))

        print(f"Latency: {elapsed:.3f}s")

    except QueryParsingError as e:
        print("ERROR:", e)

    time.sleep(12)
