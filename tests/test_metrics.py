import unittest
from evaluation.metrics import (
    evaluate_parsing,
    evaluate_item_constraints,
    evaluate_retrieval,
    evaluate_sorting,
    evaluate_fallback,
    evaluate_retrieval_result,
    evaluate_response
)
from evaluation.metrics import (
    calculate_prf,
    evaluate_ingredient_extraction,
    evaluate_context_retention,
    evaluate_latency
)
class TestParsingMetrics(unittest.TestCase):

    def test_correct_parsing(self):
        expected = {"category": "Pizza", "price_max": 15}
        actual = {"category": "Pizza", "price_max": 15}

        result = evaluate_parsing(expected, actual)

        self.assertTrue(result["passed"])
        self.assertEqual(result["accuracy"], 1.0)

    def test_incorrect_parsing(self):
        expected = {"category": "Pizza", "price_max": 15}
        actual = {"category": "Pizza", "price_max": 20}

        result = evaluate_parsing(expected, actual)

        self.assertFalse(result["passed"])
        self.assertEqual(result["accuracy"], 0.5)

    def test_ingredient_order(self):
        expected = {"exclude_ingredients": ["milk", "cheese"]}
        actual = {"exclude_ingredients": ["cheese", "milk"]}

        result = evaluate_parsing(expected, actual)

        self.assertTrue(result["passed"])

    def test_missing_ingredient(self):
        expected = {"exclude_ingredients": ["milk", "cheese"]}
        actual = {"exclude_ingredients": ["milk"]}

        result = evaluate_parsing(expected, actual)

        self.assertFalse(result["passed"])

    def test_semantic_keywords(self):
        expected = {
            "semantic_text": {
                "contains_any": ["crunchy", "crispy"]
            }
        }
        actual = {"semantic_text": "crispy chicken"}

        result = evaluate_parsing(expected, actual)

        self.assertTrue(result["passed"])

    def test_incorrect_semantic_keywords(self):
        expected = {
            "semantic_text": {
                "contains_any": ["crunchy", "crispy"]
            }
        }
        actual = {"semantic_text": "sweet"}

        result = evaluate_parsing(expected, actual)

        self.assertFalse(result["passed"])

    def test_missing_field(self):
        result = evaluate_parsing({"price_max": 15}, {})

        self.assertFalse(result["passed"])

    def test_empty_expectations(self):
        result = evaluate_parsing({}, {})

        self.assertIsNone(result["passed"])
        self.assertIsNone(result["accuracy"])



class TestRetrievalMetrics(unittest.TestCase):

    def setUp(self):
        self.item = {
            "primary_category": "Pizza",
            "price": 12,
            "calories": 450,
            "ingredients": ["cheese", "tomato", "mushroom"],
            "popular": True
        }

    def test_category(self):
        result = evaluate_item_constraints(
            {"category": "Pizza"}, self.item
        )
        self.assertTrue(result["passed"])
    def test_sorting_ascending(self):
        items = [{"price": 10}, {"price": 15}]

        expected = {
            "order_by": "price",
            "order_dir": "asc"
        }

        self.assertTrue(evaluate_sorting(expected, items))

    def test_sorting_descending(self):
        items = [{"calories": 500}, {"calories": 300}]

        expected = {
            "order_by": "calories",
            "order_dir": "desc"
        }

        self.assertTrue(evaluate_sorting(expected, items))

    def test_incorrect_sorting(self):
        items = [{"price": 15}, {"price": 10}]

        expected = {
            "order_by": "price",
            "order_dir": "asc"
        }

        self.assertFalse(evaluate_sorting(expected, items))

    def test_allowed_numeric_fallback(self):
        expected = {"allow_numeric_fallback": True}

        result = evaluate_fallback(expected, ["price_max"])

        self.assertTrue(result["passed"])

    def test_forbidden_numeric_fallback(self):
        expected = {"allow_numeric_fallback": False}

        result = evaluate_fallback(expected, ["price_max"])

        self.assertFalse(result["passed"])

    def test_dropped_exclusions(self):
        expected = {"never_relax_exclusions": True}

        result = evaluate_fallback(
            expected, ["exclude_ingredients"]
        )

        self.assertFalse(result["passed"])

    def test_complete_retrieval_success(self):
        expected = {
            "category": "Pizza",
            "price_max": 15,
            "exclude_ingredients": ["onion"],
            "order_by": "price",
            "order_dir": "asc"
        }

        items = [
            self.item,
            {**self.item, "price": 14}
        ]

        result = evaluate_retrieval_result(expected, items)

        self.assertTrue(result["passed"])

    def test_complete_retrieval_with_fallback(self):
        expected = {
            "category": "Pizza",
            "price_max": 2,
            "allow_numeric_fallback": True
        }

        result = evaluate_retrieval_result(
            expected, [self.item], ["price_max"]
        )

        self.assertTrue(result["passed"])
        self.assertFalse(result["original_constraints"]["passed"])
        self.assertTrue(result["effective_constraints"]["passed"])

    def test_complete_retrieval_forbidden_fallback(self):
        expected = {
            "category": "Pizza",
            "price_max": 2,
            "allow_numeric_fallback": False
        }

        result = evaluate_retrieval_result(
            expected, [self.item], ["price_max"]
        )

        self.assertFalse(result["passed"])

    def test_complete_retrieval_empty_results(self):
        result = evaluate_retrieval_result(
            {"category": "Pizza"}, []
        )

        self.assertFalse(result["passed"])
    def test_price_limit(self):
        result = evaluate_item_constraints(
            {"price_max": 10}, self.item
        )
        self.assertFalse(result["passed"])

    def test_calories_limit(self):
        result = evaluate_item_constraints(
            {"calories_max": 500}, self.item
        )
        self.assertTrue(result["passed"])

    def test_include_ingredients(self):
        result = evaluate_item_constraints(
            {"include_ingredients": ["mushroom"]}, self.item
        )
        self.assertTrue(result["passed"])

    def test_exclude_ingredients(self):
        result = evaluate_item_constraints(
            {"exclude_ingredients": ["cheese"]}, self.item
        )
        self.assertFalse(result["passed"])

    def test_popular(self):
        result = evaluate_item_constraints(
            {"popular_only": True}, self.item
        )
        self.assertTrue(result["passed"])

    def test_multiple_constraints(self):
        expected = {
            "category": "Pizza",
            "price_max": 15,
            "exclude_ingredients": ["onion"]
        }

        result = evaluate_item_constraints(
            expected, self.item
        )
        self.assertTrue(result["passed"])

    def test_empty_expectations(self):
        result = evaluate_item_constraints({}, self.item)
        self.assertIsNone(result["passed"])

    def test_all_items_correct(self):
        items = [
            self.item,
            {**self.item, "price": 14}
        ]

        result = evaluate_retrieval(
            {"price_max": 15}, items
        )

        self.assertTrue(result["passed"])
        self.assertEqual(result["constraint_accuracy"], 1.0)
        self.assertEqual(result["correct_items"], 2)

    def test_some_items_incorrect(self):
        items = [
            self.item,
            {**self.item, "price": 20}
        ]

        result = evaluate_retrieval(
            {"price_max": 15}, items
        )

        self.assertFalse(result["passed"])
        self.assertEqual(result["constraint_accuracy"], 0.5)
        self.assertEqual(result["correct_items"], 1)

    def test_no_retrieved_items(self):
        result = evaluate_retrieval(
            {"price_max": 15}, []
        )

        self.assertIsNone(result["passed"])
        self.assertIsNone(result["constraint_accuracy"])
    def test_allowed_numeric_margin(self):
        expected = {
            "price_max": 10,
            "allow_numeric_fallback": True
        }

        result = evaluate_retrieval_result(
            expected, [self.item], margin=0.25
        )

        self.assertTrue(result["passed"])
        self.assertTrue(result["numeric_fallback"])
        self.assertFalse(result["original_constraints"]["passed"])
        self.assertTrue(result["effective_constraints"]["passed"])

    def test_forbidden_numeric_margin(self):
        expected = {
            "price_max": 10,
            "allow_numeric_fallback": False
        }

        result = evaluate_retrieval_result(
            expected, [self.item], margin=0.25
        )

        self.assertFalse(result["passed"])

    def test_item_exceeds_numeric_margin(self):
        expected = {
            "price_max": 10,
            "allow_numeric_fallback": True
        }

        result = evaluate_retrieval_result(
            expected, [self.item], margin=0.10
        )

        self.assertFalse(result["passed"])

    def test_nearest_fallback(self):
        expected = {
            "category": "Pizza",
            "price_max": 2,
            "allow_numeric_fallback": True
        }

        result = evaluate_retrieval_result(
            expected, [self.item], mode="nearest"
        )

        self.assertTrue(result["passed"])
        self.assertTrue(result["numeric_fallback"])
        self.assertFalse(result["original_constraints"]["passed"])
        self.assertTrue(result["effective_constraints"]["passed"])

    def test_no_retrieval_expectations(self):
        result = evaluate_retrieval({}, [self.item])

        self.assertIsNone(result["passed"])
        self.assertIsNone(result["constraint_accuracy"])

class TestResponseMetrics(unittest.TestCase):

    def test_english_response(self):
        expected = {"nonempty": True, "language": "en"}
        answer = "I recommend the mushroom pizza."

        result = evaluate_response(expected, answer)

        self.assertTrue(result["passed"])
        self.assertEqual(result["accuracy"], 1.0)

    def test_arabic_with_english_menu_names(self):
        answer = (
            "عندنا الخيارات التالية: "
            "Cheese Pizza, Chocolate Lava Cake, "
            "Crispy Chicken Burger."
        )

        result = evaluate_response(
            {"language": "ar"},
            answer
        )

        self.assertTrue(result["passed"])

    def test_english_response_with_arabic_word(self):
        answer = "مرحبا, we recommend Cheese Pizza."

        result = evaluate_response(
            {"language": "ar"},
            answer
        )

        self.assertFalse(result["passed"])
    def test_arabic_response(self):
        expected = {"nonempty": True, "language": "ar"}
        answer = "أنصحك بتجربة بيتزا الفطر."

        result = evaluate_response(expected, answer)

        self.assertTrue(result["passed"])

    def test_wrong_language(self):
        expected = {"nonempty": True, "language": "ar"}
        answer = "I recommend the mushroom pizza."

        result = evaluate_response(expected, answer)

        self.assertFalse(result["passed"])
        self.assertEqual(result["accuracy"], 0.5)

    def test_empty_response(self):
        expected = {"nonempty": True, "language": "en"}

        result = evaluate_response(expected, "")

        self.assertFalse(result["passed"])
        self.assertEqual(result["accuracy"], 0.0)

    def test_unchecked_expectations(self):
        expected = {
            "nonempty": True,
            "grounded_in_menu": True
        }

        result = evaluate_response(expected, "Try our pizza.")

        self.assertIn("grounded_in_menu", result["unchecked"])

    def test_empty_expectations(self):
        result = evaluate_response({}, "Hello!")

        self.assertIsNone(result["passed"])
        self.assertIsNone(result["accuracy"])


class TestAdditionalMetrics(unittest.TestCase):

    def test_precision_recall_f1(self):
        result = calculate_prf(1, 1, 1)

        self.assertEqual(result["precision"], 0.5)
        self.assertEqual(result["recall"], 0.5)
        self.assertEqual(result["f1"], 0.5)

    def test_ingredient_extraction(self):
        result = evaluate_ingredient_extraction(
            {"include_ingredients": ["chicken", "cheese"]},
            {"include_ingredients": ["chicken", "onion"]}
        )

        self.assertEqual(result["tp"], 1)
        self.assertEqual(result["fp"], 1)
        self.assertEqual(result["fn"], 1)

    def test_context_retention(self):
        result = evaluate_context_retention(
            {"category": "Pizza", "price_max": 15},
            {"category": "Pizza", "price_max": 15},
            {"category": "Pizza", "price_max": 20}
        )

        self.assertFalse(result["passed"])
        self.assertEqual(result["accuracy"], 0.5)

    def test_latency(self):
        result = evaluate_latency([2, 4, 6, 8, 10])

        self.assertEqual(result["average"], 6.0)
        self.assertEqual(result["p50"], 6.0)
        self.assertEqual(result["p95"], 9.6)

    def test_undefined_prf(self):
        result = calculate_prf(0, 0, 0)

        self.assertIsNone(result["precision"])
        self.assertIsNone(result["recall"])
        self.assertIsNone(result["f1"])



if __name__ == "__main__":
    unittest.main()