import re
import math
def evaluate_parsing(expected, actual):
    if not expected:
        return {
            "passed": None,
            "checks": {},
            "accuracy": None
        }

    checks = {}

    for field, expected_value in expected.items():

        actual_value = actual.get(field)

        if field not in actual:
            passed = False

        elif isinstance(expected_value, dict):
            if "contains_any" in expected_value:
                text = str(actual_value or "").lower()

                passed = any(
                    word.lower() in text
                    for word in expected_value["contains_any"]
                )
            else:
                raise ValueError(f"Unsupported rule: {expected_value}")

        elif isinstance(expected_value, list):
            passed = (
                isinstance(actual_value, list)
                and set(expected_value) == set(actual_value)
            )

        else:
            passed = expected_value == actual_value

        checks[field] = {
            "expected": expected_value,
            "actual": actual_value,
            "passed": passed
        }

    correct = sum(
        check["passed"] for check in checks.values()
    )

    return {
        "passed": correct == len(checks),
        "checks": checks,
        "accuracy": correct / len(checks)
    }

def evaluate_item_constraints(expected, item):
    checks = {}

    if "category" in expected:
        checks["category"] = (
            item.get("primary_category") == expected["category"]
        )

    for field in ["price", "calories"]:
        value = item.get(field)

        if f"{field}_max" in expected:
            checks[f"{field}_max"] = (
                value is not None
                and value <= expected[f"{field}_max"]
            )

        if f"{field}_min" in expected:
            checks[f"{field}_min"] = (
                value is not None
                and value >= expected[f"{field}_min"]
            )

    ingredients = item.get("ingredients")

    if "include_ingredients" in expected:
        checks["include_ingredients"] = (
            isinstance(ingredients, list)
            and set(expected["include_ingredients"]).issubset(
                ingredients
            )
        )

    if "exclude_ingredients" in expected:
        checks["exclude_ingredients"] = (
            isinstance(ingredients, list)
            and set(expected["exclude_ingredients"]).isdisjoint(
                ingredients
            )
        )

    if "popular_only" in expected:
        checks["popular_only"] = (
            not expected["popular_only"]
            or item.get("popular") is True
        )

    return {
        "passed": all(checks.values()) if checks else None,
        "checks": checks
    }
def evaluate_retrieval(expected, items):
    if not expected:
        return {
            "passed": None,
            "constraint_accuracy": None,
            "item_checks": []
        }

    item_checks = []

    for item in items:
        result = evaluate_item_constraints(expected, item)

        item_checks.append({
            "name": item.get("name"),
            **result
        })

    evaluated = [
        item for item in item_checks
        if item["passed"] is not None
    ]

    correct = sum(item["passed"] for item in evaluated)

    return {
        "passed": (
            correct == len(evaluated)
            if evaluated else None
        ),
        "total_items": len(items),
        "correct_items": correct,
        "constraint_accuracy": (
            correct / len(evaluated)
            if evaluated else None
        ),
        "item_checks": item_checks
    }

def evaluate_sorting(expected, items):
    order_by = expected.get("order_by")
    order_dir = expected.get("order_dir", "asc")

    if not order_by:
        return None

    if not items:
        return None

    values = [item.get(order_by) for item in items]

    if any(value is None for value in values):
        return False

    expected_order = sorted(
        values,
        reverse=(order_dir == "desc")
    )

    return values == expected_order

def evaluate_fallback(expected, dropped):
    checks = {}

    numeric_fields = {
        "price_min",
        "price_max",
        "calories_min",
        "calories_max"
    }

    dropped = set(dropped or [])

    if "allow_numeric_fallback" in expected:
        checks["numeric_fallback"] = (
            expected["allow_numeric_fallback"]
            or not dropped.intersection(numeric_fields)
        )

    if expected.get("never_relax_exclusions"):
        checks["exclusions_preserved"] = (
            "exclude_ingredients" not in dropped
        )

    return {
        "passed": all(checks.values()) if checks else None,
        "checks": checks
    }
def evaluate_retrieval_result(
    expected, items, dropped=None, margin=None, mode=None
):
    expected = expected or {}
    dropped = set(dropped or [])

    numeric_fields = {
        "price_min",
        "price_max",
        "calories_min",
        "calories_max"
    }

    # 1. Evaluate original constraints
    original = evaluate_retrieval(expected, items)

    # 2. Detect numeric fallback
    numeric_fallback = (
        margin is not None
        or mode == "nearest"
        or bool(dropped.intersection(numeric_fields))
    )

    fallback = evaluate_fallback(expected, dropped)

    if numeric_fallback:
        fallback["checks"]["numeric_fallback"] = (
            expected.get("allow_numeric_fallback", False)
        )

    if fallback["checks"]:
        fallback["passed"] = all(
            fallback["checks"].values()
        )

    # 3. Adjust permitted numeric constraints
    effective_expected = expected.copy()

    if expected.get("allow_numeric_fallback"):

        for field in numeric_fields:

            if field not in effective_expected:
                continue

            if mode == "nearest" or field in dropped:
                effective_expected.pop(field)

            elif margin is not None:
                value = effective_expected[field]

                if field.endswith("_max"):
                    effective_expected[field] = (
                        value * (1 + margin)
                    )
                else:
                    effective_expected[field] = (
                        value * (1 - margin)
                    )

    # 4. Evaluate effective constraints
    effective = evaluate_retrieval(
        effective_expected, items
    )

    # 5. Evaluate sorting
    sorting = evaluate_sorting(expected, items)

    # 6. Combine results
    checks = {
        "constraints": effective["passed"],
        "sorting": sorting,
        "fallback": fallback["passed"],
        "has_results": (
            bool(items) == expected.get("has_results", True)
            if expected else None
        ),
        "mode": (
            mode == expected["mode"]
            if "mode" in expected else None
        )
    }

    scored = [
        value for value in checks.values()
        if value is not None
    ]

    return {
        "passed": all(scored) if scored else None,
        "checks": checks,
        "original_constraints": original,
        "effective_constraints": effective,
        "fallback": fallback,
        "numeric_fallback": numeric_fallback,
        "total_items": len(items)
    }
def evaluate_response(expected, answer):
    checks = {}

    text = answer.strip() if isinstance(answer, str) else ""

    if expected.get("nonempty"):
        checks["nonempty"] = bool(text)

    if "language" in expected:
        arabic_letters = re.findall(r"[\u0621-\u064A]", text)
        english_letters = re.findall(r"[a-zA-Z]", text)

        ar_count = len(arabic_letters)
        en_count = len(english_letters)

        if expected["language"] == "ar":
            checks["language"] = ar_count >= 10
        elif expected["language"] == "en":
            checks["language"] = en_count > ar_count

    unchecked = [
        field for field in expected
        if field not in checks
    ]

    return {
        "passed": all(checks.values()) if checks else None,
        "checks": checks,
        "accuracy": (
            sum(checks.values()) / len(checks)
            if checks else None
        ),
        "unchecked": unchecked
    }

def calculate_prf(tp, fp, fn):
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None

    f1 = (
        2 * tp / (2 * tp + fp + fn)
        if 2 * tp + fp + fn
        else None
    )

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1
    }

def evaluate_ingredient_extraction(expected, actual):
    tp = fp = fn = 0
    evaluated_fields = 0

    fields = [
        "include_ingredients",
        "exclude_ingredients"
    ]

    for field in fields:
        if field not in expected:
            continue

        expected_values = expected[field]

        if not isinstance(expected_values, list):
            continue

        expected_set = set(expected_values)
        actual_set = set(actual.get(field) or [])

        tp += len(expected_set & actual_set)
        fp += len(actual_set - expected_set)
        fn += len(expected_set - actual_set)

        evaluated_fields += 1

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "evaluated_fields": evaluated_fields,
        **calculate_prf(tp, fp, fn)
    }

def evaluate_latency(times):
    if not times:
        return {}

    times = sorted(times)

    def percentile(p):
        index = (len(times) - 1) * p
        lower = math.floor(index)
        upper = math.ceil(index)

        return (
            times[lower]
            + (times[upper] - times[lower])
            * (index - lower)
        )

    return {
        "average": round(sum(times) / len(times), 2),
        "p50": round(percentile(0.50), 2),
        "p95": round(percentile(0.95), 2),
        "min": round(min(times), 2),
        "max": round(max(times), 2)
    }

def evaluate_context_retention(previous, current, actual):
    fields = [
        "category",
        "price_min",
        "price_max",
        "calories_min",
        "calories_max",
        "include_ingredients",
        "exclude_ingredients"
    ]

    retained = {
        field: current[field]
        for field in fields
        if field in previous
        and field in current
        and previous[field] == current[field]
        and current[field] not in (None, [])
    }

    return evaluate_parsing(retained, actual)

def evaluate_retrieval_prf(expected, retrieved, menu):
    def item_key(item):
        return (
            item["name"].strip().casefold(),
            item["primary_category"]
        )

    relevant = {
        item_key(item)
        for item in menu
        if evaluate_item_constraints(
            expected, item
        )["passed"] is True
    }

    retrieved_keys = {
        item_key(item)
        for item in retrieved
    }

    tp = len(retrieved_keys & relevant)
    fp = len(retrieved_keys - relevant)
    fn = len(relevant - retrieved_keys)

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        **calculate_prf(tp, fp, fn)
    }