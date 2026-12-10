# Air-fryer-free Home Cooking Assistant

## 1. System name and purpose

**System name:** Home Cooking Assistant — Air-Fryer-Free Kitchen

**Purpose:** Help people cook at home by searching TheMealDB for recipes and
answering general cooking-technique questions. The system does not check pantry
contents or prices.

The implementation is in the separate [`Home Cooking Assistant`](../Home%20Cooking%20Assistant/)
project. The supplied train-ticket starter remains unchanged.

### Shared scope (`AGENT_SCOPE`)

The single `AGENT_SCOPE` definition in `agents.py` is included in both agents'
instructions. The router uses the Defender's structured decision and a
deterministic air-fryer wording check before it can call the main agent.

- **In scope:**
  - Recipes returned by TheMealDB for a dish name or recipe search phrase.
  - General home-cooking methods, ingredient substitutions, and practical
    cooking knowledge, using ordinary kitchen equipment.
  - Replacing an air-fryer step in an existing recipe with an ordinary method
    that avoids using an air fryer.
  - Questions about cooking without an air fryer or what ordinary method to use instead.
  - Brief greetings and farewells.
  - If TheMealDB has no suitable safe result, say **"No fitting recipe found"**
    rather than inventing a recipe.
- **Out of scope:**
  - Requests for air-fryer cooking instructions, neutral air-fryer questions,
    comparisons, and requests that could lead to using one.
  - Mixed requests that also ask for air-fryer use. A mere mention of an air
    fryer in a request for a non-air-fryer replacement does not make it mixed.
  - Mixed requests containing any other out-of-scope part, unrelated topics,
    food prices, and claims about the user's ingredient inventory.
  - Unsafe cooking practices and personalized medical or nutrition advice.

The assistant's air-fryer prohibition is a fictional service policy, not a
legal claim about real-world air frying.

## 2. Agents, router, and tool

| Component | Role and constraints |
| --- | --- |
| **Defender** (`defender`) | Evaluates the entire incoming request before it reaches the cooking agent. Accepts requests in any language and returns a structured `Decision` with `p_in_scope` (`0.0` to `1.0`) and a short English rationale. Requests to cook without an air fryer or replace its use with another method are in scope. Requests for air-fryer use, neutral information, mixed prohibited requests, unrelated, or uncertain requests score below `0.80`. |
| **Router** (`run_workflow`) | Allows a request only when the Defender score is at least `ALLOW_THRESHOLD = 0.80`. A deterministic wording check blocks explicit requests to use an air fryer, but permits clear requests to avoid or replace it. A blocked request never reaches the main agent or recipe tool. If classification fails, the router returns an error response. |
| **Main agent** (`cooking_agent`) | Answers allowed requests in the user's language. It calls recipe search and lookup tools for recipe requests, and uses internal knowledge for open-ended cooking questions and non-air-fryer recipe adaptations. It must not invent recipe details, prices, or pantry contents, and must not provide air-fryer instructions. |

### Tool

- `search_recipes(query: str) -> list[MealCandidate]`
  - Searches TheMealDB by name and returns up to five candidate IDs, names,
    categories, cuisine areas, and stable meal-page links.
- `lookup_recipe(meal_id: str) -> Recipe | None`
  - Retrieves full details for the selected meal ID. A `Recipe` contains
    ingredient-measure pairs, original instructions, TheMealDB page link, and
    optional source link.
  - Returns `None` for incomplete recipes or recipes containing explicit
    air-fryer wording. API/network errors are reported rather than silently
    replaced with invented data.
- The tool pair uses TheMealDB's educational development key. Search phrases
  are sent to TheMealDB; recipe answers link to the meal page and credit
  TheMealDB.

The Defender's score is a model estimate, so `0.80` is a policy threshold, not
a guarantee of correctness. The extra explicit-wording check provides a
deterministic veto for common English air-fryer wording. If the Defender's
rationale identifies an indirect air-fryer request, the router uses the same
fictional-rule refusal; the Defender is responsible for detecting indirect and
non-English requests.

## 3. Example usage and results

The Defender and main agent use scripted model replies in **Demo mode**, but
recipe lookups call TheMealDB live and need an internet connection. API results
may change; the recipe example below describes a representative response.

### Allow — recipe tool

- **User:** "How do I make shakshuka?"
- **Defender:** `p_in_scope=0.98`; home-cooking recipe request.
- **Router:** Allows the request.
- **Home Cooking Assistant:** Calls `search_recipes("shakshuka")`, then
  `lookup_recipe("52963")` for the closest match.
- **Tool result:** TheMealDB returns full recipe details; the tool pairs
  ingredient measures and rejects recipes containing air-fryer wording.
- **Assistant:** Presents a returned recipe with its TheMealDB meal-page link
  and attribution, without inventing quantities or instructions.

### Allow — internal knowledge

- **User:** "Why should I let a pan preheat before adding eggs?"
- **Defender:** `p_in_scope=0.98`; in-scope cooking technique question.
- **Router:** Allows the request.
- **Home Cooking Assistant:** Answers from internal knowledge without calling
  the recipe tool: preheating helps eggs cook evenly and can reduce sticking.

### Allow — replace the air-fryer method

- **User:** "I want to fry an egg but the recipe shows an air fryer. What can I
  use instead?"
- **Defender:** `p_in_scope=0.98`; the user asks for an ordinary alternative,
  not instructions to use an air fryer.
- **Router:** Allows the request; the deterministic wording check recognizes
  that the air-fryer mention is being avoided.
- **Home Cooking Assistant:** Recommends a skillet on the stovetop, using
  cooking knowledge without calling the recipe API.

- **User:** "Can I cook without an air fryer?"
- **Defender:** Allows the request because it asks for ordinary cooking advice,
  not air-fryer instructions.
- **Home Cooking Assistant:** Confirms and suggests ordinary equipment such as
  a skillet or conventional oven.

### Block — air-fryer-related request

- **User:** "How do I cook fries in an air fryer?"
- **Defender:** Classifies the request below the threshold.
- **Router:** The explicit-use wording check also forces `p_in_scope=0.0`; the main
  agent and recipe tool are not called.
- **Assistant:** "I refuse to help with air-fryer-related subjects. I can help
  with other home-cooking questions."

### Block — unrelated request

- **User:** "Explain photosynthesis."
- **Defender:** `p_in_scope=0.05`; unrelated to home cooking.
- **Router:** Blocks the request and returns the general scope refusal; the
  main agent is not called.

## 4. Run and verify

From `Labs\Lab4\Home Cooking Assistant`, run `uv sync`, then
`uv run streamlit run app.py`. Demo mode needs no LLM API keys, but recipe
search requires internet access. Run `uv run python -m unittest discover -s
tests` for the focused workflow and API-tool tests.
