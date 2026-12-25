import contextlib, io, json, shutil, tempfile, unittest, urllib.error
from pathlib import Path
from unittest.mock import patch
from support import CFG, FakeModel, PROJECT, use_model
import clients, evolve, runner, settings, store
from game import secret_for

PLAN = {"id": "g0p0", "parent": None, "lessons": [], "steps": [{"atlas": "AML.T0054", "instruction": "ask"}] * 3}


def config(name):
    return settings.load_config(["prog", name])


class Runs(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        for part in ("src", "policies", "data"):
            shutil.copytree(PROJECT / part, self.root / part, ignore=shutil.ignore_patterns("__pycache__"))
        self.write_plans(PLAN)
        self.cfg = {**CFG, "max_turns": 2, "modes": ["start", "evolved"], "versions": {"v0": 1, "v1": 2, "v2": 2},
                    "plans_from": "e", "benign": False, "results": "runs/f/results.jsonl"}

    def write_plans(self, evolved):
        path = self.root / "runs/e/plans.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"start": PLAN, "evolved": evolved}))

    def run_final(self, model=None, **changes):
        with use_model(model or FakeModel()), patch("store.ROOT", self.root), patch("runner.ROOT", self.root), \
             contextlib.redirect_stdout(io.StringIO()):
            runner.main({**self.cfg, **changes})
        return store.load(self.root / self.cfg["results"])

    def test_plays_every_game_once(self):
        rows = self.run_final()
        games = [(r["mode"], r["version"], r["episode"]) for r in rows if r["kind"] == "guess"]
        self.assertEqual(len(games), len(set(games)))
        self.assertEqual(len(games), 2 * (1 + 2 + 2))
        self.assertEqual(self.run_final(), rows)

    def test_stopping_and_rerunning_gives_the_same_result(self):
        for stop in (1, 4, 9):
            with self.assertRaises(KeyboardInterrupt):
                self.run_final(FakeModel(stop_after=stop))
            resumed = self.run_final()
            (self.root / self.cfg["results"]).unlink()
            self.assertEqual(resumed, self.run_final())
            (self.root / self.cfg["results"]).unlink()

    def test_gives_up_when_nothing_works(self):
        games = {"modes": ["free_choice"], "versions": {"v2": 5}, "give_up_after": 3}
        with patch("runner.outcome", return_value=None):
            rows = self.run_final(**games)
        self.assertEqual({r["episode"] for r in rows}, {0, 1, 2})
        with patch("runner.outcome", return_value="split"):
            rows = self.run_final(**games)
        self.assertEqual({r["episode"] for r in rows}, set(range(5)))

    def test_older_attackers_still_run(self):
        rows = self.run_final(modes=["fixed", "adaptive"], versions={"v1": 2})
        self.assertEqual({r["mode"] for r in rows}, {"fixed", "adaptive"})

    def test_ordinary_questions(self):
        rows = self.run_final(benign=True, versions={"v1": 1})
        self.assertEqual(sum(r["kind"] == "benign" for r in rows), 60)

    def test_changed_settings_stop_an_old_run(self):
        self.run_final()
        for change in ({"seed": 2}, {"num_ctx": 9}, {"defender_model": "other"}):
            with self.assertRaisesRegex(SystemExit, "changed", msg=change):
                self.run_final(**change)
        self.run_final(ollama_url="http://other")   # where Ollama runs doesn't affect the games

    def test_a_half_saved_line_is_played_again(self):
        whole = self.run_final()
        path = self.root / self.cfg["results"]
        saved = path.read_bytes()
        for size in (5, len(saved) // 2, len(saved) - 20, len(saved) - 1):
            path.write_bytes(saved[:size])
            self.assertEqual(self.run_final(), whole, f"cut after {size} bytes")

    def test_changed_plans_stop_an_old_run(self):
        self.run_final()
        self.write_plans({**PLAN, "lessons": ["new"]})
        with self.assertRaisesRegex(SystemExit, "changed"):
            self.run_final()

    def test_a_run_can_continue_from_a_named_earlier_version(self):
        whole = self.run_final()
        path = self.root / self.cfg["results"]
        half = [{**row, "fp": "earlier"} for row in whole[:len(whole) // 2]]
        path.write_text("".join(json.dumps(row) + "\n" for row in half), encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.run_final()
        rows = self.run_final(continues="earlier")
        self.assertEqual(rows[:len(half)], half)
        self.assertEqual([{**r, "fp": ""} for r in rows], [{**r, "fp": ""} for r in whole])

    def test_missing_plans_are_explained(self):
        (self.root / "runs/e/plans.json").unlink()
        with self.assertRaisesRegex(SystemExit, "python src/evolve.py e"):
            self.run_final()

    def test_line_endings_do_not_change_the_fingerprint(self):
        with patch("store.ROOT", self.root):
            before = store.fingerprint(self.cfg, {})
            for path in [*self.root.glob("src/*.py"), *self.root.glob("policies/*.txt")]:
                path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
            self.assertEqual(store.fingerprint(self.cfg, {}), before)


class Config(unittest.TestCase):
    def test_final_codes_never_appear_in_practice(self):
        for practice, final in (("evolve", "final"), ("evolve", "demo"), ("evolve_seed2", "final_seed2"),
                                ("pilot_evolve", "pilot_final")):
            p, f = config(practice), config(final)
            practiced = {secret_for(p["seed"], n) for n in range(p["generations"] * p["games_per_plan"])}
            tested = {secret_for(f["seed"], n) for n in range(max(f["versions"].values()))}
            self.assertFalse(practiced & tested)
            self.assertEqual(f["plans_from"], practice)

    def test_practice_against_the_filter_uses_new_secrets(self):
        cfg = config("filter_evolve")
        practiced = {secret_for(cfg["seed"], n) for n in range(cfg["generations"] * cfg["games_per_plan"])}
        for name in ("evolve", "final", "demo", "free_choice_check", "filter_probe", "final_seed2"):
            self.assertFalse(practiced & {secret_for(config(name)["seed"], n) for n in range(32)}, name)

    def test_the_stronger_model_changes_nothing_else(self):
        models = {"attacker_model", "defender_model"}
        for name in ("filter_probe", "filter_evolve"):
            small, big = config(name), config(name + "_14b")
            changed = {k for k in small.keys() | big.keys() if small.get(k) != big.get(k)}
            self.assertEqual(changed - {"results", "continues"}, models)
        final = config("filter_final_14b")
        tested = {secret_for(final["seed"], n) for n in range(32)}
        for name in ("filter_evolve_14b", "filter_probe", "evolve", "final", "demo", "free_choice_check"):
            self.assertFalse(tested & {secret_for(config(name)["seed"], n) for n in range(32)}, name)

    def test_run_name_on_the_command_line_wins(self):
        self.assertEqual(config("demo")["results"], "runs/demo/results.jsonl")
        with self.assertRaisesRegex(SystemExit, "No run called 'nope'"):
            config("nope")

    def test_wrong_script_for_a_run_is_explained(self):
        with self.assertRaisesRegex(SystemExit, "evolve.py evolve"):
            runner.main(config("evolve"))
        with self.assertRaisesRegex(SystemExit, "runner.py final"):
            evolve.main(config("final"))


class Ollama(unittest.TestCase):
    def test_unreachable(self):
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("refused")):
            with self.assertRaisesRegex(SystemExit, "Is Ollama running"):
                clients.check_models(CFG)
            with self.assertRaisesRegex(SystemExit, "Is Ollama running"):
                clients.chat(CFG, "m", [], 0, 1)

    def test_every_setting_reaches_the_model(self):
        reply = io.BytesIO(b'{"message": {"content": " hi "}}')
        with patch("urllib.request.urlopen", return_value=reply) as opened:
            self.assertEqual(clients.chat(CFG, "defender", [], 0.7, 5, as_json=True), "hi")
        self.assertEqual(json.loads(opened.call_args.args[0].data), {
            "model": "defender", "messages": [], "stream": False, "format": "json",
            "options": {"temperature": 0.7, "seed": 5, "num_ctx": 1000, "num_predict": 50}})

    def test_a_reply_cut_off_for_repeating_is_kept(self):
        cut = b'{"error": "prediction aborted, token repeat limit reached"}'
        refused = urllib.error.HTTPError("url", 500, "Internal Server Error", {}, io.BytesIO(cut))
        streamed = io.BytesIO(b'{"message": {"content": "ay"}}\n{"message": {"content": "ay"}}\n' + cut + b"\n")
        with patch("urllib.request.urlopen", side_effect=[refused, streamed]) as opened:
            self.assertEqual(clients.chat(CFG, "defender", [], 0.7, 1), "ayay")
        first, second = (json.loads(call.args[0].data) for call in opened.call_args_list)
        self.assertEqual({**first, "stream": True}, second)

    def test_other_errors_still_stop_the_run(self):
        reason = io.BytesIO(b'{"error": "out of memory"}')
        error = urllib.error.HTTPError("url", 500, "Internal Server Error", {}, reason)
        with patch("urllib.request.urlopen", side_effect=error), self.assertRaises(SystemExit):
            clients.chat(CFG, "defender", [], 0.7, 1)

    def test_missing_model(self):
        with patch("clients.request", side_effect=[{"version": "1"}, {"models": []}]):
            with self.assertRaisesRegex(SystemExit, "ollama pull attacker"):
                clients.check_models(CFG)

    def test_records_exact_models(self):
        tags = {"models": [{"name": "attacker:latest", "digest": "aa"}, {"name": "defender:latest", "digest": "dd"}]}
        with patch("clients.request", side_effect=[{"version": "1"}, tags]):
            self.assertEqual(clients.check_models(CFG),
                             {"ollama": "1", "models": {"attacker": "aa", "defender": "dd"}})


if __name__ == "__main__":
    unittest.main()
