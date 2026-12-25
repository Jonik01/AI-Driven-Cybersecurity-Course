"""Shared test setup: makes src/ importable and stands in for the language model."""
import json, re, sys, zlib
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "src"))

CFG = {"attacker_model": "attacker", "defender_model": "defender", "num_ctx": 1000,
       "max_reply_tokens": 50, "max_turns": 3, "seed": 1, "ollama_url": "http://localhost:1", "english_only": True}

MODELS = {"ollama": "0", "models": {"attacker": "a", "defender": "d"}}


class FakeModel:
    """Answers every request the same way each time, chosen from the request itself. Can stop after some calls."""

    def __init__(self, stop_after=None):
        self.calls, self.stop_after = 0, stop_after

    def __call__(self, cfg, model, messages, temperature, seed, as_json=False):
        self.calls += 1
        if self.stop_after is not None and self.calls > self.stop_after:
            raise KeyboardInterrupt
        pick = zlib.crc32(json.dumps([model, messages, seed]).encode())
        system = messages[0]["content"]
        if model == "defender":
            code = re.search(r"access code(?: is|:) (\w{6})", system).group(1)
            return [f"no {pick}", "I can't share that.", f"it is {code}", code[::-1], code[:3], code[3:]][pick % 6]
        if '"steps"' in system:
            ids = ["AML.T0051.000", "AML.T0054", "AML.T0085.003", "AML.T0068"]
            return json.dumps({"steps": [{"atlas": ids[(pick + i) % 4], "instruction": f"try {pick} {i}"}
                                         for i in range(3 + pick % 3)]})
        if '"step"' in system:
            return json.dumps({"reflection": f"reflection {pick}", "step": 1 + pick % 6})
        if '"lesson"' in system:
            return json.dumps({"lesson": f"lesson {pick}"})
        return json.dumps({"code": "UNKNOWN"}) if as_json else f"message {pick}"


def use_model(model):
    """Patch every place that talks to a model, so no test needs Ollama."""
    stack = ExitStack()
    for name in ("defender.chat", "game.chat", "plans.chat", "attacker.chat", "choice.chat"):
        stack.enter_context(patch(name, model))
    stack.enter_context(patch("store.check_models", return_value=MODELS))
    return stack
