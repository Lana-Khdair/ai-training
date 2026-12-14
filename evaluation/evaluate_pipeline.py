import time

from chatbot.pipeline import ask_waiter_with_memory
import argparse
import tempfile
from unittest.mock import patch
from evaluation.metrics import (
    evaluate_parsing,
    evaluate_retrieval_result,
    evaluate_response
)
import json
from pathlib import Path

DATASET_PATH = (
    Path(__file__).parent / "datasets" / "customer_queries.json"
)


def load_dataset():
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)

def evaluate_case(case):
    start = time.perf_counter()

    # Run the actual chatbot
    result = ask_waiter_with_memory(
        case["query"],
        session_id=None,
        debug=True
    )

    debug = result["debug"]

    # Extract actual pipeline outputs
    parsed = debug["parsed_query"]

    items = [
        hit["payload"]
        for hit in debug["retrieved_items"]
    ]

    answer = result["answer"]

    # Evaluate each component
    parsing = evaluate_parsing(
        case.get("expected_parsing", {}),
        parsed
    )

    retrieval = evaluate_retrieval_result(
        expected=case.get("expected_retrieval", {}),
        items=items,
        dropped=debug["dropped"],
        margin=debug["margin"],
        mode=debug["mode"]
    )

    response = evaluate_response(
        case.get("expected_response", {}),
        answer
    )

    return {
        "case_id": case["id"],
        "query": case["query"],
        "parsing": parsing,
        "retrieval": retrieval,
        "response": response,
        "actual_parsing": parsed,
        "retrieved_items": items,
        "answer": answer,
        "fallback": debug["fallback"],
        "dropped": debug["dropped"],
        "margin": debug["margin"],
        "response_time_seconds": round(
            time.perf_counter() - start, 2
        )
    }

RESULTS_PATH = (
    Path(__file__).parent
    / "results"
    / "pipeline"
    / "pipeline_results.json"
)

SLEEP = 12

def load_existing_results():
    if not RESULTS_PATH.exists():
        return {}

    with RESULTS_PATH.open("r", encoding="utf-8") as file:
        results = json.load(file)

    return {
        result["case_id"]: result
        for result in results
    }
def run_evaluation(limit=None, resume=False):
    cases = load_dataset()

    if limit is not None:
        cases = cases[:limit]

    results = load_existing_results() if resume else {}

    # Select only failed or missing cases
    pending_cases = [
        case for case in cases
        if results.get(case["id"], {}).get(
            "execution_status"
        ) != "success"
    ]

    print(f"Total cases: {len(cases)}")
    print(f"Already completed: {len(cases) - len(pending_cases)}")
    print(f"Remaining cases: {len(pending_cases)}")

    RESULTS_PATH.parent.mkdir(
        parents=True, exist_ok=True
    )

    # Keep evaluation sessions separate from real customers
    with tempfile.TemporaryDirectory() as temp_dir:

        test_db = Path(temp_dir) / "evaluation.db"

        with patch("chatbot.memory.MEMORY_DB_PATH", test_db):

            for index, case in enumerate(pending_cases, start=1):

                print(f"\n[{index}/{len(pending_cases)}] {case['id']}")
                print(case["query"])

                rate_limited = False

                try:
                    result = evaluate_case(case)
                    result["execution_status"] = "success"

                    for stage in ["parsing", "retrieval", "response"]:
                        print(f"{stage}: {result[stage]['passed']}")

                    print(
                        f"Time: {result['response_time_seconds']}s"
                    )

                except Exception as error:
                    result = {
                        "case_id": case["id"],
                        "query": case["query"],
                        "execution_status": "error",
                        "error": str(error)
                    }

                    print(f"Error: {error}")

                    rate_limited = (
                        getattr(error, "status_code", None) == 429
                        or "rate_limit" in str(error).lower()
                    )

                # Add or replace the result
                results[case["id"]] = result

                # Save after every query
                with RESULTS_PATH.open("w", encoding="utf-8") as file:
                    json.dump(
                        list(results.values()),
                        file,
                        ensure_ascii=False,
                        indent=2
                    )

                if rate_limited:
                    print("\nRate limit reached. Resume later.")
                    break

                if index < len(pending_cases):
                    time.sleep(SLEEP)

    print(f"\nResults saved to: {RESULTS_PATH}")

    return list(results.values())
if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=None
    )

    parser.add_argument(
        "--resume",
        action="store_true"
    )

    args = parser.parse_args()

    run_evaluation(
        limit=args.limit,
        resume=args.resume
    )