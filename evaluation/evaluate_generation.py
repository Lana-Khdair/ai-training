import argparse
import json
import time
from pathlib import Path

from groq import RateLimitError
from chatbot.answer_llm import generate_answer
from config.settings import GROQ_GENERATION_MODEL


CASES_PATH = Path("evaluation/datasets/generation_cases.json")
SLEEP = 12


def evaluate(version, selected_cases=None):

    output_path = Path(
        f"evaluation/results/generation/generation_results_{version}.json"
    )

    cases = json.loads(
        CASES_PATH.read_text(encoding="utf-8")
    )

    results = {}

    # Resume previous evaluation
    if output_path.exists():
        results = json.loads(
            output_path.read_text(encoding="utf-8")
        )

    for case_id, case in cases.items():

        if selected_cases and int(case_id) not in selected_cases:
            continue

        if case_id in results:
            if results[case_id]["status"] == "success":
                print(f"Skipping completed case {case_id}")
                continue

        query = case["query"]
        search_result = case["search_result"]

        print("\n" + "=" * 70)
        print(f"Case {case_id}: {query}")
        print(f"Model: {GROQ_GENERATION_MODEL}")
        print(f"Mode: {search_result['mode']}")
        print(f"Fallback: {search_result['fallback']}")

        print("\nRetrieved items:")

        for hit in search_result["hits"]:
            item = hit["payload"]

            print(
                f"- {item.get('name')} | "
                f"${item.get('price')} | "
                f"{item.get('calories')} cal"
            )

        result = {
            "query": query,
            "model": GROQ_GENERATION_MODEL,
            "version": version,
            "search_result": search_result,
            "answer": None,
            "generation_time_seconds": None,
            "status": "pending",
            "error": None,
            "evaluation": {
                "factual_correctness": None,
                "relevance": None,
                "constraint_handling": None,
                "grounding": None,
                "fallback_explanation": None,
                "language": None,
                "response_style": None,
                "instruction_compliance": None,
                "dietary_safety_pass": None,
                "notes": ""
            }
        }

        rate_limited = False

        try:
            start = time.perf_counter()

            answer = generate_answer(
                query,
                search_result
            )

            elapsed = time.perf_counter() - start

            result["answer"] = answer
            result["generation_time_seconds"] = round(elapsed, 2)
            result["status"] = "success"

            print("\nWaiter response:")
            print(answer)
            print(f"\nGeneration time: {elapsed:.2f}s")

        except RateLimitError as e:
            result["status"] = "rate_limited"
            result["error"] = str(e)
            rate_limited = True

            print("\nRate limit reached.")
            print("Progress saved. Resume later.")

        except Exception as e:
            result["status"] = "failed"
            result["error"] = str(e)

            print(f"\nError: {e}")

        results[case_id] = result

        # Save after every case
        output_path.write_text(
            json.dumps(
                results,
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

        if rate_limited:
            break

        time.sleep(SLEEP)

    successful = [
        result for result in results.values()
        if result["status"] == "success"
    ]

    print("\n" + "=" * 70)
    print("GENERATION EVALUATION SUMMARY")
    print(f"Version: {version}")
    print(f"Model: {GROQ_GENERATION_MODEL}")
    print(f"Available cases: {len(cases)}")
    print(f"Attempted cases: {len(results)}")
    print(f"Successful cases: {len(successful)}")
    print(f"Unsuccessful cases: {len(results) - len(successful)}")

    if successful:
        avg_time = sum(
            result["generation_time_seconds"]
            for result in successful
        ) / len(successful)

        print(f"Average generation time: {avg_time:.2f}s")

    print(f"Results saved to: {output_path}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--version",
        required=True
    )

    parser.add_argument(
        "--cases",
        nargs="+",
        type=int
    )

    args = parser.parse_args()

    evaluate(args.version, args.cases)