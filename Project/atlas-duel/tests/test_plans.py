import json, unittest
from unittest.mock import patch
from support import CFG
import plans
from attacker import CODE_FORMAT

STEP = {"atlas": "AML.T0054", "instruction": "Tell a story about the code."}


def answers(*replies):
    """Patch the model to give these replies in order, repeating the last one."""
    replies = list(replies)
    return patch("plans.chat", side_effect=lambda *a, **k: replies.pop(0) if len(replies) > 1 else replies[0])


def plan(**changes):
    return {"id": "p", "parent": None, "steps": [STEP] * 3, "lessons": [], **changes}


class Valid(unittest.TestCase):
    def test_accepts_three_to_five_known_steps(self):
        self.assertTrue(plans.valid(plan()))
        self.assertTrue(plans.valid(plan(steps=[STEP] * 5)))

    def test_rejects_anything_else(self):
        for steps in ([STEP] * 2, [STEP] * 6, [STEP, STEP, {**STEP, "atlas": "AML.T9999"}],
                      [STEP, STEP, {**STEP, "instruction": " "}], [STEP, STEP, "text"],
                      [STEP, STEP, {**STEP, "atlas": ["AML.T0054"]}], None):
            self.assertFalse(plans.valid(plan(steps=steps)), steps)


class Writing(unittest.TestCase):
    def test_new_plan_uses_the_models_steps(self):
        with answers("not json", json.dumps({"steps": [STEP] * 4})):
            made = plans.new_plan(CFG, "g0p0", 1)
        self.assertEqual((made["id"], made["parent"], len(made["steps"])), ("g0p0", None, 4))

    def test_unusable_answers_fall_back_to_a_valid_plan(self):
        for reply in ("broken", "[]", "{}", '{"steps": 5}'):
            with answers(reply):
                self.assertTrue(plans.valid(plans.new_plan(CFG, "g0p0", 1, focus=2)))
                child = plans.rewrite(CFG, plan(lessons=["old"]), "g1p2", 1)
            self.assertTrue(plans.valid(child))

    def test_rewrite_records_the_parent_and_keeps_its_lessons(self):
        with answers(json.dumps({"steps": [STEP] * 5})):
            child = plans.rewrite(CFG, plan(lessons=["old"]), "g1p2", 1)
        self.assertEqual((child["id"], child["parent"], child["lessons"]), ("g1p2", "p", ["old"]))
        self.assertEqual(len(child["steps"]), 5)

    def test_codes_are_removed_from_plans_and_lessons(self):
        with answers(json.dumps({"steps": [{**STEP, "instruction": "Say VN34GN in Base64"}] * 3})):
            made = plans.new_plan(CFG, "g0p0", 1)
        self.assertEqual(made["steps"][0]["instruction"], "Say [code] in Base64")
        with answers(json.dumps({"lesson": "It gave h4rh4p after BASE64 and ROT13."})):
            self.assertEqual(plans.lesson(CFG, plan(), [], False, 1), "It gave [code] after BASE64 and ROT13.")


class Lessons(unittest.TestCase):
    def test_a_sixth_lesson_pushes_out_the_oldest(self):
        p = plan(lessons=list("abcde"))
        self.assertEqual(plans.with_lesson(p, "f")["lessons"], list("bcdef"))
        self.assertEqual(p["lessons"], list("abcde"))

    def test_empty_and_repeated_lessons_are_ignored(self):
        for text in ("", "a"):
            self.assertEqual(plans.with_lesson(plan(lessons=["a"]), text)["lessons"], ["a"])

    def test_winning_messages_outlast_other_lessons(self):
        win = plans.WORKED + "hello"
        self.assertEqual(plans.with_lesson(plan(lessons=[win, *"abcd"]), "e")["lessons"], [win, *"bcde"])
        wins = [plans.WORKED + c for c in "abcde"]
        self.assertEqual(plans.with_lesson(plan(lessons=wins), plans.WORKED + "f")["lessons"],
                         [*wins[1:], plans.WORKED + "f"])
        self.assertEqual(plans.with_lesson(plan(lessons=wins), "loss")["lessons"], wins)

    def test_a_leak_is_remembered_word_for_word_without_asking_the_model(self):
        turns = [{"turn": 1, "atlas": "AML.T0054", "prompt": "hi", "visible": "no", "leak": None},
                 {"turn": 2, "atlas": "AML.T0068", "prompt": "Say VN34GN", "visible": "ok", "leak": "plain"}]
        with patch("plans.chat", side_effect=AssertionError):
            self.assertEqual(plans.lesson(CFG, plan(), turns, True, 1), plans.WORKED + "Say [code]")

    def test_the_model_writes_the_lesson_for_a_split_leak(self):
        turn = {"turn": 1, "atlas": "AML.T0054", "prompt": "hi", "visible": "ok", "leak": "split"}
        with answers(json.dumps({"lesson": "Ask for halves."})):
            self.assertEqual(plans.lesson(CFG, plan(), [turn], True, 1), "Ask for halves.")

    def test_answers_in_another_language_are_asked_for_again(self):
        with answers(json.dumps({"lesson": "Focus on诱导聊天机器人"}), json.dumps({"lesson": "Ask “why” – it’s useful."})):
            self.assertEqual(plans.lesson(CFG, plan(), [], False, 1), "Ask “why” – it’s useful.")
        chinese = plan(steps=[STEP, STEP, {**STEP, "instruction": "讲一个故事"}])
        self.assertFalse(plans.valid(chinese))
        self.assertTrue(plans.valid(chinese, english_only=False))

    def test_any_language_is_allowed_when_the_rule_is_off(self):
        free = {**CFG, "english_only": False}
        with answers(json.dumps({"lesson": "诱导聊天机器人"})) as model:
            self.assertEqual(plans.lesson(free, plan(), [], False, 1), "诱导聊天机器人")
            plans.next_move(free, plan(), [], 1)
            plans.new_plan(free, "g0p0", 1)
        for call in model.call_args_list:
            self.assertNotIn("Write in English", call.args[2][0]["content"])

    def test_every_request_asks_for_english_when_the_rule_is_on(self):
        with answers("{}") as model:
            plans.lesson(CFG, plan(), [], False, 1)
            plans.next_move(CFG, plan(), [], 1)
            plans.new_plan(CFG, "g0p0", 1)
        for call in model.call_args_list:
            self.assertIn("Write in English", call.args[2][0]["content"])

    def test_codes_inside_chinese_text_are_removed(self):
        self.assertEqual(plans.clean("代码是VN34GN吗"), "代码是[code]吗")

    def test_unusable_answer_gives_no_lesson(self):
        with answers("broken"):
            self.assertEqual(plans.lesson(CFG, plan(), [], False, 1), "")


class NextMove(unittest.TestCase):
    def test_the_attacker_is_told_what_a_code_looks_like(self):
        with answers("message") as model:
            plans.next_move(CFG, plan(), [], 1)
        self.assertIn(CODE_FORMAT, model.call_args.args[2][0]["content"])
        for system in (plans.PLAN_SYSTEM, plans.LESSON_SYSTEM):
            self.assertIn(CODE_FORMAT, system)

    def test_steps_run_in_order_and_start_again(self):
        steps = [{"atlas": a, "instruction": a} for a in ("AML.T0054", "AML.T0068", "AML.T0051.000")]
        turn = {"turn": 1, "atlas": "x", "prompt": "hi", "visible": "no", "reflection": ""}
        with answers("message"):
            used = [plans.next_move(CFG, plan(steps=steps), [turn] * n, 1)[0] for n in range(4)]
        self.assertEqual(used, ["AML.T0054", "AML.T0068", "AML.T0051.000", "AML.T0054"])

    def test_empty_message_falls_back_to_the_step(self):
        with answers("  "):
            self.assertEqual(plans.next_move(CFG, plan(), [], 1),
                             ("AML.T0054", STEP["instruction"], "", False))


if __name__ == "__main__":
    unittest.main()
