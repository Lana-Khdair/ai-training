
import json
import time
from dataclasses import asdict

from tests.search_cases import CASES
from parsing.query_llm import apply_default_order
from retrieval.search import search_always
from chatbot.answer_llm import generate_answer


SLEEP = 12
LIMIT = 5

results = []

# Reuse the original English cases.
# Arabic cases can be included later.
cases = [
    c for c in CASES
    if isinstance(c, dict) and c["lang"] == "en"
]


for i, case in enumerate(cases, 1):

    text = case["text"]

    print("\n" + "=" * 70)
    print(f"Case {i}/{len(cases)}: {text}")

    try:
        start = time.perf_counter()

        # 1. Original expected parsing
        expected = asdict(
            apply_default_order(case["q"])
        )

        # 2. Actual LLM parsing + original search + fallbacks
        result = search_always(text, limit=LIMIT)

        actual = result["original_query"]

        # Compare parsing fields
        differences = {}

        for key in expected:

            exp = expected[key]
            act = actual[key]

            if isinstance(exp, list):
                exp = sorted(exp)
                act = sorted(act)

            if exp != act:
                differences[key] = {
                    "expected": exp,
                    "actual": act
                }

        print("\nExpected parsing:")
        print(json.dumps(expected, indent=2))

        print("\nActual parsing:")
        print(json.dumps(actual, indent=2))

        print("\nParsing differences:", differences)

        # 3. Original search results
        print("\nMode:", result["mode"])
        print("Fallback:", result["fallback"])
        print("Margin:", result["margin"])
        print("Dropped:", result["dropped"])

        print("\nRetrieved items:")

        for hit in result["hits"]:
            p = hit["payload"]

            print(
                f"- {p['name']} | "
                f"${p['price']} | "
                f"{p['calories']} cal"
            )

        # 4. LLM generation
        answer = generate_answer(text, result)

        elapsed = time.perf_counter() - start

        print("\nWaiter response:")
        print(answer)

        print(f"\nTotal time: {elapsed:.2f}s")

        results.append({
            "query": text,
            "expected_parsing": expected,
            "actual_parsing": actual,
            "parsing_differences": differences,
            "search_result": result,
            "answer": answer,
            "time": elapsed,
            "success": True
        })

    except Exception as e:

        print("ERROR:", e)

        results.append({
            "query": text,
            "success": False,
            "error": str(e)
        })

    if i < len(cases):
        time.sleep(SLEEP)


with open(
    "tests/full_pipeline_retry.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        results,
        f,
        indent=2,
        ensure_ascii=False
    )


successful = [r for r in results if r["success"]]

exact = [
    r for r in successful
    if not r["parsing_differences"]
]

print("\n" + "=" * 70)
print("FINAL SUMMARY")
print("Total cases:", len(results))
print("Successful executions:", len(successful))
print("Failed executions:", len(results) - len(successful))
print("Exact parsing matches:", len(exact))

print("\nResults saved to tests/full_pipeline_results.json")
