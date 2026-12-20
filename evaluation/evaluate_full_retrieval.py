import json
from pathlib import Path
from dataclasses import fields

from parsing.query_llm import ParsedQuery
from retrieval.search import search_with_fallback, get_client
from restaurant.menu import get_menu_items
from config.settings import QDRANT_COLLECTION

from evaluation.metrics import (
    evaluate_retrieval_prf,
    calculate_prf
)

BASE = Path(__file__).parent


def load_json(path):
    return json.loads(
        (BASE / path).read_text(encoding="utf-8")
    )


def main():

    # Load original evaluation results
    backup = (
        BASE / "results/pipeline/pipeline_results_limit10.json"
    )

    source = (
        backup
        if backup.exists()
        else BASE / "results/pipeline/pipeline_results.json"
    )

    results = json.loads(
        source.read_text(encoding="utf-8")
    )

    dataset = {
        case["id"]: case
        for case in load_json(
            "datasets/customer_queries.json"
        )
    }

    menu = get_menu_items()

    if not menu:
        raise ValueError("Menu is empty.")

    # Get the total number of indexed items
    collection_size = get_client().count(
        collection_name=QDRANT_COLLECTION,
        exact=True
    ).count

    full_limit = max(10, collection_size)

    print(f"Menu items: {len(menu)}")
    print(f"Indexed items: {collection_size}")
    print(f"Full retrieval limit: {full_limit}")

    allowed_types = {
        "category",
        "price",
        "calories",
        "ingredients",
        "popularity",
        "multiple"
    }

    selected = [
        result for result in results
        if result.get("execution_status") == "success"
        and dataset[result["case_id"]].get("type")
        in allowed_types
    ]

    if len(selected) != 30:
        raise ValueError(
            f"Expected 30 baseline cases, found {len(selected)}. "
            "Check the original evaluation backup."
        )

    valid_fields = {
        f.name for f in fields(ParsedQuery)
    }

    summary = {}

    for label, limit in [
        ("limited_retrieval", 10),
        ("full_retrieval", full_limit)
    ]:

        tp = fp = fn = 0
        evaluated_cases = 0

        for result in selected:

            case = dataset[result["case_id"]]
            expected = case["expected_retrieval"]

            # Reuse the existing parsed query
            parsed = ParsedQuery(**{
                key: value
                for key, value in
                result["actual_parsing"].items()
                if key in valid_fields
            })

            # Search directly without calling Groq
            search_result = search_with_fallback(
                parsed,
                text=case["query"],
                limit=limit
            )

            retrieved = [
                hit["payload"]
                for hit in search_result["hits"]
            ]

            scores = evaluate_retrieval_prf(
                expected,
                retrieved,
                menu
            )

            tp += scores["tp"]
            fp += scores["fp"]
            fn += scores["fn"]

            evaluated_cases += 1

            print(
                f"{label} | {case['id']} | "
                f"Retrieved: {len(retrieved)}"
            )

        metrics = calculate_prf(tp, fp, fn)

        summary[label] = {
            "limit": limit,
            "evaluated_queries": evaluated_cases,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            **{
                f"{key}_pct": (
                    round(value * 100, 2)
                    if value is not None else None
                )
                for key, value in metrics.items()
            }
        }

    output = BASE / "results/retrieval_comparison.json"

    output.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print(json.dumps(summary, indent=4))
    print(f"\nResults saved to: {output}")


if __name__ == "__main__":
    main()