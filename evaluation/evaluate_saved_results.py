import json
from pathlib import Path
from restaurant.menu import get_menu_items
from evaluation.metrics import evaluate_retrieval_prf
from evaluation.metrics import (
    calculate_prf,
    evaluate_ingredient_extraction,
    evaluate_context_retention,
    evaluate_latency
)

BASE = Path(__file__).parent


def load_json(path):
    return json.loads(
        (BASE / path).read_text(encoding="utf-8")
    )


def percentage(value):
    return round(value * 100, 2) if value is not None else None


def stage_accuracy(results, stage):
    scored = [
        r[stage]["passed"]
        for r in results
        if r.get(stage, {}).get("passed") is not None
    ]

    return percentage(
        sum(scored) / len(scored)
    ) if scored else None


def main():

    # Load saved pipeline results and datasets
    results = load_json(
        "results/pipeline/pipeline_results.json"
    )

    dataset = {
        case["id"]: case
        for case in load_json(
            "datasets/customer_queries.json"
        )
    }

    results = [
        r for r in results
        if r.get("execution_status") == "success"
    ]

    # 1. Ingredient extraction evaluation
    tp = fp = fn = evaluated_fields = 0

    for result in results:
        case = dataset[result["case_id"]]

        scores = evaluate_ingredient_extraction(
            case.get("expected_parsing") or {},
            result["actual_parsing"]
        )

        tp += scores["tp"]
        fp += scores["fp"]
        fn += scores["fn"]
        evaluated_fields += scores["evaluated_fields"]

    prf = calculate_prf(tp, fp, fn)

    # 2. Context retention evaluation
    conversations = load_json(
        "datasets/conversations.json"
    )

    conversation_results = load_json(
        "results/conversation/conversation_results.json"
    )

    correct = total = 0

    for conv in conversations:
        report = conversation_results.get(conv["id"], {})
        turns = report.get("turns", [])

        for result in turns:
            index = result["turn"] - 1

            if index < 1 or index >= len(conv["turns"]):
                continue

            if result.get("execution_status") != "success":
                continue

            previous = (
                conv["turns"][index - 1]
                .get("expected_parsing") or {}
            )

            current = (
                conv["turns"][index]
                .get("expected_parsing") or {}
            )

            evaluation = evaluate_context_retention(
                previous,
                current,
                result["actual_parsing"]
            )

            checks = evaluation["checks"]

            correct += sum(
                check["passed"]
                for check in checks.values()
            )

            total += len(checks)

    # 3. Performance evaluation
    latency = evaluate_latency([
        r["response_time_seconds"]
        for r in results
    ])
    # Retrieval precision, recall and F1
    menu = get_menu_items()

    if not menu:
        raise ValueError("Menu is empty.")

    menu_keys = [
        (item["name"].strip().casefold(),
         item["primary_category"])
        for item in menu
    ]

    if len(menu_keys) != len(set(menu_keys)):
        raise ValueError("Duplicate menu item identifiers.")

    allowed_types = {
        "category",
        "price",
        "calories",
        "ingredients",
        "popularity",
        "multiple"
    }

    retrieval_tp = retrieval_fp = retrieval_fn = 0
    retrieval_cases = 0

    for result in results:
        case = dataset[result["case_id"]]

        if case.get("type") not in allowed_types:
            continue

        expected = case.get("expected_retrieval") or {}

        if not expected:
            continue

        scores = evaluate_retrieval_prf(
            expected,
            result["retrieved_items"],
            menu
        )

        retrieval_tp += scores["tp"]
        retrieval_fp += scores["fp"]
        retrieval_fn += scores["fn"]

        retrieval_cases += 1

    retrieval_prf = calculate_prf(
        retrieval_tp,
        retrieval_fp,
        retrieval_fn
    )
    full_retrieval = load_json(
        "results/retrieval_comparison.json"
    )["full_retrieval"]
    conversation_turns = [
        turn
        for report in conversation_results.values()
        for turn in report.get("turns", [])
        if turn.get("execution_status") == "success"
    ]

    session_checks = [
        turn["session_correct"]
        for turn in conversation_turns
        if isinstance(turn.get("session_correct"), bool)
    ]
    # 4. Final summary
    summary = {
        "evaluated_queries": len(results),

        "parsing": {
            "accuracy_pct": stage_accuracy(results, "parsing"),
            "ingredient_extraction": {
                **{
                    f"{key}_pct": percentage(value)
                    for key, value in prf.items()
                },
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "evaluated_fields": evaluated_fields
            }
        },

        "retrieval": {
            "baseline_rule_based_accuracy_pct": stage_accuracy(
                results, "retrieval"
            ),

            "full_menu_evaluation": {
                "indexed_items": full_retrieval["limit"],
                "evaluated_queries": full_retrieval["evaluated_queries"],
                "precision_pct": full_retrieval["precision_pct"],
                "recall_pct": full_retrieval["recall_pct"],
                "f1_pct": full_retrieval["f1_pct"],
                "tp": full_retrieval["tp"],
                "fp": full_retrieval["fp"],
                "fn": full_retrieval["fn"]
            }
        },
        "response_generation": {
            "basic_accuracy_pct": stage_accuracy(
                results, "response"
            )
        },

        "conversation": {
            "evaluated_turns": len(conversation_turns),

            "parsing_accuracy_pct": stage_accuracy(
                conversation_turns, "parsing"
            ),

            "retrieval_accuracy_pct": stage_accuracy(
                conversation_turns, "retrieval"
            ),

            "basic_response_accuracy_pct": stage_accuracy(
                conversation_turns, "response"
            ),

            "context_retention_accuracy_pct": percentage(
                correct / total
            ) if total else None,

            "correct_retained_fields": correct,
            "total_retained_fields": total,

            "session_consistency_pct": percentage(
                sum(session_checks) / len(session_checks)
            ) if session_checks else None,

            "performance_seconds": evaluate_latency([
                turn["response_time_seconds"]
                for turn in conversation_turns
            ])
        },

        "performance_seconds": latency
    }

    # Save results
    output = BASE / "results" / "evaluation_summary.json"

    output.write_text(
        json.dumps(summary, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    print(json.dumps(summary, indent=4))
    print(f"\nResults saved to: {output}")


if __name__ == "__main__":
    main()