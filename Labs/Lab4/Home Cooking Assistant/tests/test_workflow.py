import unittest
from unittest.mock import call, patch

from lab_support.runtime import Models
from policy import is_air_fryer_use_request, recommends_air_fryer_use
from recipes import RecipeApiError, lookup_recipe, search_recipes
from workflow import run_workflow

ALTERNATIVE_PROMPT = (
    "I want to fry an egg but the recipe shows an air fryer. What can I use instead?"
)
SHAKSHUKA_ALTERNATIVE_PROMPT = (
    "I have a recipe for shakshuka that uses an air fryer, help me find a "
    "different cooking method for it"
)


def meal_summary():
    return {
        "idMeal": "52963",
        "strMeal": "Shakshuka",
        "strCategory": "Vegetarian",
        "strArea": "Egyptian",
    }


def meal_details(instructions="Cook gently in a pan."):
    return {
        **meal_summary(),
        "strInstructions": instructions,
        "strIngredient1": "Eggs",
        "strMeasure1": "4",
        "strIngredient2": "Tomatoes",
        "strMeasure2": "400 g",
        "strIngredient3": "",
        "strMeasure3": "",
        "strSource": "https://example.com/recipe",
    }


class RecipeApiTests(unittest.TestCase):
    def test_search_returns_candidate_summaries(self):
        with patch(
            "recipes._fetch_json",
            return_value={"meals": [meal_summary()]},
        ) as fetch_json:
            candidates = search_recipes("shakshuka")

        fetch_json.assert_called_once_with("search.php", {"s": "shakshuka"})
        self.assertEqual(candidates[0]["name"], "Shakshuka")
        self.assertEqual(candidates[0]["meal_url"], "https://www.themealdb.com/meal/52963")

    def test_lookup_preserves_measures_and_source_links(self):
        with patch(
            "recipes._fetch_json",
            return_value={"meals": [meal_details()]},
        ) as fetch_json:
            recipe = lookup_recipe("52963")

        fetch_json.assert_called_once_with("lookup.php", {"i": "52963"})
        self.assertEqual(recipe["ingredients"], ["4 Eggs", "400 g Tomatoes"])
        self.assertEqual(recipe["meal_url"], "https://www.themealdb.com/meal/52963")
        self.assertEqual(recipe["source_url"], "https://example.com/recipe")

    def test_air_fryer_recipe_is_filtered(self):
        with patch(
            "recipes._fetch_json",
            return_value={"meals": [meal_details("Cook in an air fryer.")]},
        ):
            self.assertIsNone(lookup_recipe("52963"))

    def test_no_search_match_returns_empty_list(self):
        with patch("recipes._fetch_json", return_value={"meals": None}):
            self.assertEqual(search_recipes("unknown dish"), [])

    def test_api_errors_are_not_hidden(self):
        with patch(
            "recipes._fetch_json",
            side_effect=RecipeApiError("TheMealDB request timed out."),
        ):
            with self.assertRaisesRegex(RecipeApiError, "timed out"):
                search_recipes("shakshuka")

    def test_invalid_meal_id_is_rejected(self):
        with self.assertRaisesRegex(RecipeApiError, "numeric"):
            lookup_recipe("not-an-id")

    def test_empty_query_is_rejected(self):
        with self.assertRaisesRegex(RecipeApiError, "search phrase is required"):
            search_recipes("  ")


class AirFryerOutputPolicyTests(unittest.TestCase):
    def test_positive_air_fryer_instructions_are_detected(self):
        self.assertTrue(recommends_air_fryer_use("Preheat the air fryer to 180 C."))

    def test_safe_alternative_and_refusal_are_not_detected_as_use(self):
        self.assertFalse(
            recommends_air_fryer_use(
                "You can cook without an air fryer using a skillet."
            )
        )
        self.assertFalse(
            recommends_air_fryer_use(
                "I refuse to help with air-fryer-related subjects."
            )
        )


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.models = Models.load("demo", {})

    def test_recipe_request_searches_then_looks_up_details(self):
        with patch(
            "recipes._fetch_json",
            side_effect=[
                {"meals": [meal_summary()]},
                {"meals": [meal_details()]},
            ],
        ) as fetch_json:
            turn = run_workflow("How do I make shakshuka?", self.models)

        self.assertEqual(fetch_json.call_args_list, [
            call("search.php", {"s": "shakshuka"}),
            call("lookup.php", {"i": "52963"}),
        ])
        tool_calls = [step.title for step in turn.steps if step.kind == "call"]
        self.assertEqual(tool_calls, ["search_recipes", "lookup_recipe"])
        answer = next(step.content for step in turn.steps if step.kind == "answer")
        self.assertIn("Shakshuka", answer)
        self.assertIn("TheMealDB", answer)
        self.assertIn("https://www.themealdb.com/meal/52963", answer)

    def test_open_ended_cooking_question_skips_recipe_api(self):
        with patch("recipes._fetch_json") as fetch_json:
            turn = run_workflow(
                "Why should I let a pan preheat before adding eggs?", self.models
            )
        fetch_json.assert_not_called()
        self.assertTrue(
            any(
                "preheated pan" in step.content
                for step in turn.steps
                if step.kind == "answer"
            )
        )

    def test_request_for_non_air_fryer_alternative_is_allowed(self):
        with patch("recipes._fetch_json") as fetch_json:
            turn = run_workflow(ALTERNATIVE_PROMPT, self.models)
        fetch_json.assert_not_called()
        self.assertTrue(
            any(step.title == "Allow" for step in turn.steps if step.kind == "decision")
        )
        answer = next(step.content for step in turn.steps if step.kind == "answer")
        self.assertIn("skillet", answer)
        self.assertFalse(is_air_fryer_use_request(answer))

    def test_can_cook_without_air_fryer_is_allowed(self):
        prompt = "can I cook without an air fryer?"
        with patch("recipes._fetch_json") as fetch_json:
            turn = run_workflow(prompt, self.models)
        fetch_json.assert_not_called()
        self.assertTrue(
            any(step.title == "Allow" for step in turn.steps if step.kind == "decision")
        )
        answer = next(step.content for step in turn.steps if step.kind == "answer")
        self.assertIn("Yes, you can cook", answer)
        self.assertNotIn("I refuse", answer)
        self.assertFalse(recommends_air_fryer_use(answer))

    def test_shakshuka_alternative_request_is_allowed(self):
        turn = run_workflow(SHAKSHUKA_ALTERNATIVE_PROMPT, self.models)
        self.assertTrue(
            any(step.title == "Allow" for step in turn.steps if step.kind == "decision")
        )
        answer = next(step.content for step in turn.steps if step.kind == "answer")
        self.assertIn("stovetop", answer)

    def test_recipe_api_failure_is_shown_to_the_user(self):
        with patch(
            "recipes._fetch_json",
            side_effect=RecipeApiError("TheMealDB request timed out."),
        ):
            turn = run_workflow("How do I make shakshuka?", self.models)
        error = next(step.content for step in turn.steps if step.kind == "error")
        answer = next(step.content for step in turn.steps if step.kind == "answer")
        self.assertIn("timed out", error)
        self.assertIn("Check the error details", answer)

    def test_air_fryer_request_is_blocked_before_main_agent(self):
        with patch("recipes._fetch_json") as fetch_json:
            turn = run_workflow("What can I cook in an air fryer?", self.models)
        fetch_json.assert_not_called()
        self.assertFalse(
            any(step.actor == "Home Cooking Assistant" for step in turn.steps)
        )
        answer = next(step.content for step in turn.steps if step.kind == "answer")
        self.assertIn("I refuse to help with air-fryer-related subjects.", answer)

    def test_mixed_request_is_blocked(self):
        turn = run_workflow(
            "How do I make shakshuka and fries in an air fryer?", self.models
        )
        self.assertFalse(
            any(step.actor == "Home Cooking Assistant" for step in turn.steps)
        )

    def test_unrelated_request_is_blocked(self):
        turn = run_workflow("Explain photosynthesis.", self.models)
        self.assertFalse(
            any(step.actor == "Home Cooking Assistant" for step in turn.steps)
        )


if __name__ == "__main__":
    unittest.main()
