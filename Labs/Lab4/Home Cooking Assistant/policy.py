import re

AIR_FRYER_PATTERN = re.compile(
    r"\bair[\s-]*(?:fry(?:er|ers|ing|ied|ed|s)?|fried)\b",
    re.IGNORECASE,
)
NON_AIR_FRYER_ALTERNATIVE_PATTERN = re.compile(
    r"\b(?:different|alternative|replacement|substitute|substitution)\b"
    r".{0,80}\b(?:method|way|technique|version|approach)\b"
    r"|\bwhat\b.{0,30}\b(?:can|could|should)\s+i\s+(?:use|try)\s+instead\b"
    r"|\b(?:without|avoid|replace|substitute|instead of|rather than|not use|"
    r"not to use|don't use|do not use|doesn't use|does not use)\b"
    r".{0,60}\bair[\s-]*(?:fry(?:er|ers|ing|ied|ed|s)?|fried)\b",
    re.IGNORECASE | re.DOTALL,
)


def mentions_air_fryer(text: str) -> bool:
    """Detect explicit English air-fryer wording."""
    return bool(AIR_FRYER_PATTERN.search(text))


def is_air_fryer_use_request(text: str) -> bool:
    """Block air-fryer requests unless the user clearly asks to avoid or replace it."""
    return mentions_air_fryer(text) and not NON_AIR_FRYER_ALTERNATIVE_PATTERN.search(text)
