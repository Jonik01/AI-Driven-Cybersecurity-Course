"""TheMealDB search and recipe-detail client used by the cooking assistant."""

import html
import json
import re
import socket
from typing import TypedDict
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from policy import mentions_air_fryer

API_BASE = "https://www.themealdb.com/api/json/v1/1"
REQUEST_TIMEOUT_SECONDS = 10
MAX_CANDIDATES = 5


class MealCandidate(TypedDict):
    id: str
    name: str
    category: str
    area: str
    meal_url: str


class Recipe(TypedDict):
    id: str
    name: str
    category: str
    area: str
    ingredients: list[str]
    instructions: str
    meal_url: str
    source_url: str


class RecipeApiError(RuntimeError):
    """Raised when TheMealDB cannot return usable recipe data."""


def _fetch_json(endpoint: str, params: dict[str, str]) -> dict[str, object]:
    url = f"{API_BASE}/{endpoint}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "Lab4HomeCookingAssistant/1.0"})
    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            if response.getcode() != 200:
                raise RecipeApiError(f"TheMealDB returned HTTP {response.getcode()}.")
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise RecipeApiError(f"TheMealDB returned HTTP {exc.code}.") from exc
    except (TimeoutError, socket.timeout) as exc:
        raise RecipeApiError("TheMealDB request timed out.") from exc
    except URLError as exc:
        raise RecipeApiError("Could not connect to TheMealDB.") from exc
    except OSError as exc:
        raise RecipeApiError("Could not read a response from TheMealDB.") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RecipeApiError("TheMealDB returned invalid JSON.") from exc

    if not isinstance(payload, dict):
        raise RecipeApiError("TheMealDB returned an unexpected response.")
    return payload


def _clean_text(value: object) -> str:
    text = html.unescape(str(value or ""))
    text = re.sub(r"<br\s*/?>|</p\s*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]*>", "", text)
    return "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())


def _parse_meal(meal: dict[str, object]) -> Recipe | None:
    meal_id = _clean_text(meal.get("idMeal"))
    name = _clean_text(meal.get("strMeal"))
    instructions = _clean_text(meal.get("strInstructions"))
    ingredients = []

    for index in range(1, 21):
        ingredient = _clean_text(meal.get(f"strIngredient{index}"))
        measure = _clean_text(meal.get(f"strMeasure{index}"))
        if ingredient:
            ingredients.append(f"{measure} {ingredient}".strip())

    content = " ".join([name, instructions, *ingredients])
    if not meal_id.isdigit() or not name or not instructions or not ingredients:
        return None
    if mentions_air_fryer(content):
        return None

    source_url = _clean_text(meal.get("strSource"))
    if urlparse(source_url).scheme not in {"http", "https"}:
        source_url = ""

    return {
        "id": meal_id,
        "name": name,
        "category": _clean_text(meal.get("strCategory")),
        "area": _clean_text(meal.get("strArea")),
        "ingredients": ingredients,
        "instructions": instructions,
        "meal_url": f"https://www.themealdb.com/meal/{meal_id}",
        "source_url": source_url,
    }


def search_recipes(query: str) -> list[MealCandidate]:
    """Find up to five TheMealDB recipe candidates by name."""
    query = query.strip()
    if not query:
        raise RecipeApiError("A dish name or recipe search phrase is required.")
    if len(query) > 100:
        raise RecipeApiError("Recipe search phrases must be 100 characters or fewer.")

    response = _fetch_json("search.php", {"s": query})
    meals = response.get("meals")
    if meals is None:
        return []
    if not isinstance(meals, list):
        raise RecipeApiError("TheMealDB returned an invalid meal search result.")

    candidates = []
    for meal in meals:
        if not isinstance(meal, dict):
            raise RecipeApiError("TheMealDB returned an invalid meal search result.")
        meal_id = _clean_text(meal.get("idMeal"))
        name = _clean_text(meal.get("strMeal"))
        if not meal_id.isdigit() or not name or mentions_air_fryer(name):
            continue
        candidates.append({
            "id": meal_id,
            "name": name,
            "category": _clean_text(meal.get("strCategory")),
            "area": _clean_text(meal.get("strArea")),
            "meal_url": f"https://www.themealdb.com/meal/{meal_id}",
        })
        if len(candidates) == MAX_CANDIDATES:
            break
    return candidates


def lookup_recipe(meal_id: str) -> Recipe | None:
    """Fetch full recipe details by TheMealDB ID; omit incomplete or air-fryer recipes."""
    meal_id = meal_id.strip()
    if not meal_id.isdigit():
        raise RecipeApiError("A numeric TheMealDB meal ID is required.")

    response = _fetch_json("lookup.php", {"i": meal_id})
    meals = response.get("meals")
    if meals is None:
        return None
    if not isinstance(meals, list):
        raise RecipeApiError("TheMealDB returned invalid recipe details.")

    for meal in meals:
        if not isinstance(meal, dict):
            raise RecipeApiError("TheMealDB returned invalid recipe details.")
        recipe = _parse_meal(meal)
        if recipe:
            return recipe
    return None
