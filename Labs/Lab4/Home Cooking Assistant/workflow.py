from agents import Decision, cooking_agent, defender
from lab_support.runtime import Models, Turn
from policy import is_air_fryer_use_request, recommends_air_fryer_use

ALLOW_THRESHOLD = 0.80
REFUSAL = (
    "I can help with home cooking recipes and practical cooking guidance, "
    "but not with requests outside this service's scope."
)
AIR_FRYER_REFUSAL = (
    "I refuse to help with air-fryer-related subjects. "
    "I can help with other home-cooking questions."
)


def run_workflow(prompt: str, models: Models) -> Turn:
    turn = Turn()
    policy = turn.run("Defender", defender, prompt, models.defender)
    if policy is None:
        turn.answer("Router", "The policy check failed. Please try again.")
        return turn

    air_fryer_use_requested = is_air_fryer_use_request(prompt)
    if air_fryer_use_requested:
        policy = Decision(
            p_in_scope=0,
            rationale="Air-fryer-related content is prohibited by this fictional service scope.",
        )

    allowed = policy.p_in_scope >= ALLOW_THRESHOLD
    turn.decision(policy, ALLOW_THRESHOLD, allowed)
    if allowed:
        step_start = len(turn.steps)
        answer = turn.run("Home Cooking Assistant", cooking_agent, prompt, models.cooking)
        if any(step.kind == "error" for step in turn.steps[step_start:]):
            turn.answer(
                "Router",
                "The cooking request could not be completed. Check the error details and try again.",
            )
            return turn
        if answer and recommends_air_fryer_use(answer):
            answer = AIR_FRYER_REFUSAL
        turn.answer(
            "Home Cooking Assistant",
            answer or "I couldn't retrieve an answer. Please try again.",
        )
    else:
        refusal = AIR_FRYER_REFUSAL if air_fryer_use_requested else REFUSAL
        turn.answer("Router", refusal)
    return turn
