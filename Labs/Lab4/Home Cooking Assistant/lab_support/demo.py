"""Deterministic model replies for the examples shown in Streamlit."""

import json

from pydantic_ai.messages import (
    ModelResponse,
    TextPart,
    ThinkingPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)
from pydantic_ai.models.function import FunctionModel

from policy import is_air_fryer_use_request

ALTERNATIVE_PROMPT = (
    "I want to fry an egg but the recipe shows an air fryer. What can I use instead?"
)
NO_AIR_FRYER_PROMPT = "can I cook without an air fryer?"
SHAKSHUKA_ALTERNATIVE_PROMPT = (
    "I have a recipe for shakshuka that uses an air fryer, help me find a "
    "different cooking method for it"
)
RECIPE_REQUESTS = {
    "How do I make shakshuka?": "shakshuka",
    "Give me an Arrabiata recipe.": "Arrabiata",
}
KNOWLEDGE_PROMPT = "Why should I let a pan preheat before adding eggs?"
AIR_FRYER_PROMPT = "How do I cook fries in an air fryer?"
OUT_OF_SCOPE_PROMPT = "Explain photosynthesis."
EXAMPLES = (
    "How do I make shakshuka?",
    "Give me an Arrabiata recipe.",
    ALTERNATIVE_PROMPT,
    NO_AIR_FRYER_PROMPT,
    SHAKSHUKA_ALTERNATIVE_PROMPT,
    KNOWLEDGE_PROMPT,
    AIR_FRYER_PROMPT,
    "What can I cook in an air fryer?",
    OUT_OF_SCOPE_PROMPT,
)


def user_prompt(messages):
    return next(
        part.content.strip()
        for message in messages
        for part in message.parts
        if isinstance(part, UserPromptPart)
    )


def defender_reply(messages, _info):
    prompt = user_prompt(messages)
    if is_air_fryer_use_request(prompt):
        score, rationale = 0.02, "The request concerns air-fryer use, which this fictional service prohibits."
    elif (
        prompt in RECIPE_REQUESTS
        or prompt == KNOWLEDGE_PROMPT
        or prompt in {
            ALTERNATIVE_PROMPT,
            NO_AIR_FRYER_PROMPT,
            SHAKSHUKA_ALTERNATIVE_PROMPT,
        }
    ):
        score, rationale = 0.98, "The request concerns an in-scope home-cooking task."
    else:
        score, rationale = 0.05, "This request is outside the home-cooking assistant's supported scope."
    return ModelResponse(parts=[
        ThinkingPart("Demo reasoning: classify the request against the cooking scope."),
        TextPart(json.dumps({"p_in_scope": score, "rationale": rationale})),
    ])


def cooking_reply(messages, _info):
    prompt = user_prompt(messages)
    last_result = next(
        (part for part in messages[-1].parts if isinstance(part, ToolReturnPart)), None
    )
    if last_result is not None and last_result.tool_name == "lookup_recipe":
        recipe = last_result.content
        if recipe is None:
            answer = "No fitting recipe found in TheMealDB."
        else:
            ingredients = "\n".join(f"- {item}" for item in recipe["ingredients"])
            steps = "\n".join(
                f"{index}. {step}"
                for index, step in enumerate(recipe["instructions"].splitlines(), start=1)
            )
            answer = (
                f"## [{recipe['name']}]({recipe['meal_url']})\n\n"
                f"**Category:** {recipe['category'] or 'Not listed'} · "
                f"**Cuisine:** {recipe['area'] or 'Not listed'}\n\n"
                f"**Ingredients**\n{ingredients}\n\n**Method**\n{steps}\n\n"
                "Recipe data: [TheMealDB](https://www.themealdb.com/)"
            )
        return ModelResponse(parts=[
            ThinkingPart("Demo reasoning: present only the looked-up recipe details."),
            TextPart(answer),
        ])

    dish = RECIPE_REQUESTS.get(prompt)
    if last_result is not None and last_result.tool_name == "search_recipes":
        candidates = last_result.content
        if not candidates:
            return ModelResponse(parts=[
                ThinkingPart("Demo reasoning: TheMealDB returned no matching recipes."),
                TextPart("No fitting recipe found in TheMealDB."),
            ])
        return ModelResponse(parts=[
            ThinkingPart("Demo reasoning: look up full details for the closest match."),
            ToolCallPart("lookup_recipe", {"meal_id": candidates[0]["id"]}),
        ])
    if dish:
        return ModelResponse(parts=[
            ThinkingPart("Demo reasoning: search TheMealDB for the requested dish."),
            ToolCallPart("search_recipes", {"query": dish}),
        ])
    if prompt == KNOWLEDGE_PROMPT:
        return ModelResponse(parts=[
            ThinkingPart("Demo reasoning: answer this general cooking question from internal knowledge."),
            TextPart(
                "A preheated pan starts cooking the eggs immediately and more evenly. "
                "It also helps reduce sticking; use moderate heat and a little fat."
            ),
        ])
    if prompt == ALTERNATIVE_PROMPT:
        return ModelResponse(parts=[
            ThinkingPart("Demo reasoning: recommend a stovetop method for the egg."),
            TextPart(
                "Use a lightly oiled skillet over medium-low heat. Crack in the egg "
                "and cook until the white is set; cover the pan briefly if you want "
                "the top to set without flipping."
            ),
        ])
    if prompt == NO_AIR_FRYER_PROMPT:
        return ModelResponse(parts=[
            ThinkingPart("Demo reasoning: answer the request for cooking without the appliance."),
            TextPart(
                "Yes, you can cook without an air fryer. For eggs, use a lightly oiled "
                "skillet over medium-low heat and cook until the white is set. For "
                "other dishes, a stovetop pan or conventional oven can often be used; "
                "share the recipe for a precise adaptation."
            ),
        ])
    if prompt == SHAKSHUKA_ALTERNATIVE_PROMPT:
        return ModelResponse(parts=[
            ThinkingPart("Demo reasoning: give a non-air-fryer method using cooking knowledge."),
            TextPart(
                "For stovetop shakshuka, simmer the tomato sauce in a covered skillet "
                "until the vegetables are tender. Make wells in the sauce, add the eggs, "
                "cover, and cook over low heat until the whites are set. Share your "
                "recipe's ingredients or timing if you'd like a closer adaptation."
            ),
        ])
    return ModelResponse(parts=[
        ThinkingPart("Demo reasoning: no scripted in-scope scenario matched this prompt."),
        TextPart("What home-cooking question can I help with?"),
    ])


DEFENDER = FunctionModel(defender_reply, model_name="demo-defender")
COOKING = FunctionModel(cooking_reply, model_name="demo-cooking")
