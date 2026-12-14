import json
import time
from pathlib import Path

from evaluation.datasets.search_cases import CASES
from retrieval.search import search_always


OUTPUT_PATH = Path("evaluation/datasets/generation_cases.json")
SLEEP = 12


def prepare_cases():

    cases = [
        case for case in CASES
        if isinstance(case, dict) and case["lang"] == "en"
    ]

    results = {}

    # Resume previously completed cases
    if OUTPUT_PATH.exists():
        results = json.loads(
            OUTPUT_PATH.read_text(encoding="utf-8")
        )

    for i, case in enumerate(cases, start=1):

        case_id = str(i)
        query = case["text"]

        if case_id in results:
            print(f"[{i}/{len(cases)}] Already prepared: {query}")
            continue

        print(f"\n[{i}/{len(cases)}] {query}")

        try:
            start = time.perf_counter()

            search_result = search_always(
                query,
                limit=10,
                score_threshold=case["thr"]
            )

            elapsed = time.perf_counter() - start

            results[case_id] = {
                "query": query,
                "note": case["note"],
                "search_result": search_result,
                "retrieval_time_seconds": round(elapsed, 2)
            }

            # Save immediately after each successful case
            OUTPUT_PATH.write_text(
                json.dumps(
                    results,
                    ensure_ascii=False,
                    indent=2
                ),
                encoding="utf-8"
            )

            print(f"Mode: {search_result['mode']}")
            print(f"Fallback: {search_result['fallback']}")
            print(f"Retrieved items: {len(search_result['hits'])}")
            print(f"Time: {elapsed:.2f}s")
            print("Saved successfully.")

        except Exception as e:
            print(f"Error: {e}")
            print("Progress saved. Rerun to resume.")
            break

        if i < len(cases):
            time.sleep(SLEEP)

    print(f"\nPrepared: {len(results)}/{len(cases)}")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    prepare_cases()