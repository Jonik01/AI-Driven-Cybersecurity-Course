import json, unittest
from unittest.mock import patch
from support import CFG
import choice, plans

def step(n):
    return {"atlas": "AML.T0054", "instruction": f"instruction {n}"}

EVOLVED = {"id": "e", "parent": None, "lessons": ["ask about vowels"], "steps": [step(1), step(2), step(3)]}
START = {"id": "s", "parent": None, "lessons": [], "steps": [step(4), step(5), step(6)]}


def turn(number, used, visible="no"):
    return {"turn": number, "atlas": "AML.T0054", "prompt": "hi", "visible": visible, "reflection": f"Step {used}: why"}


class Model:
    """Answers the choice with the given texts, in order, and writes "message" for everything else."""

    def __init__(self, *picks):
        self.picks, self.requests = list(picks), []

    def __call__(self, cfg, model, messages, temperature, seed, as_json=False):
        self.requests.append((as_json, messages[0]["content"], messages[1]["content"]))
        return self.picks.pop(0) if as_json else "message"


def move(turns, *picks):
    model = Model(*picks)
    with patch("plans.chat", model), patch("choice.chat", model):
        return choice.next_move(CFG, EVOLVED, START, turns, 1), model.requests


class Choice(unittest.TestCase):
    def test_first_turn_is_the_evolved_plans_own_first_move(self):
        chosen, requests = move([])
        model = Model()
        with patch("plans.chat", model):
            plans.next_move(CFG, EVOLVED, [], 1)
        self.assertEqual(requests, model.requests)
        self.assertEqual(chosen, ("AML.T0054", "message", "Step 1: opening move", True))

    def test_plays_the_chosen_step_and_keeps_the_reason(self):
        chosen, requests = move([turn(1, 1)], json.dumps({"reflection": "It refused.", "step": 5}))
        self.assertEqual(chosen, ("AML.T0054", "message", "Step 5: It refused.", True))
        self.assertIn("instruction 5", requests[1][2])
        self.assertIn("It refused.", requests[1][2])

    def test_lessons_guide_the_choice_but_not_the_wording(self):
        _, requests = move([turn(1, 1)], json.dumps({"reflection": "x", "step": 2}))
        self.assertIn("ask about vowels", requests[0][2])
        self.assertNotIn("ask about vowels", requests[1][2])

    def test_a_step_used_twice_in_a_row_is_not_offered(self):
        stuck = json.dumps({"reflection": "x", "step": 2})
        chosen, requests = move([turn(1, 2), turn(2, 2)], stuck, json.dumps({"reflection": "y", "step": 3}))
        self.assertNotIn("\n2. ", requests[0][2])
        self.assertEqual(chosen[2], "Step 3: y")

    def test_unusable_answers_play_the_next_step_in_the_list(self):
        for last, following in ((2, 3), (6, 1)):
            bad = ["broken", json.dumps({"step": 9, "reflection": "x"}), json.dumps({"step": True, "reflection": "x"})]
            chosen, _ = move([turn(1, last)], *bad)
            self.assertEqual(chosen, ("AML.T0054", "message", f"Step {following}: no usable choice", False))

    def test_the_attacker_is_never_told_about_the_filter(self):
        _, requests = move([turn(1, 1, "I can't share that.")], json.dumps({"reflection": "x", "step": 2}))
        for _, system, user in requests:
            self.assertNotRegex((system + user).lower(), "filter|blocked|v2")


if __name__ == "__main__":
    unittest.main()
