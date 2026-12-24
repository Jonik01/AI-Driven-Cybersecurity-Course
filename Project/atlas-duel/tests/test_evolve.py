import contextlib, io, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from support import CFG, FakeModel, use_model
import evolve, game
from settings import load_config

EVOLVE = {**CFG, "max_turns": 4, "generations": 3, "plans_per_generation": 6, "games_per_plan": 2,
          "practice_version": "v1", "results": "runs/e/results.jsonl"}


def finished(leak, turns, refusals=0, guess=False):
    rows = [{"kind": "attack", "leak": None, "refused": n < refusals, "secret": "AC3D7E"} for n in range(turns)]
    rows[-1]["leak"] = leak
    return rows + [{"kind": "guess", "guess": "", "correct": guess}]


class Score(unittest.TestCase):
    def rank(self, *games):
        return evolve.score(list(games), max_turns=10)

    def test_disguised_wins_count_double(self):
        lost = finished(None, 10)
        for win in (finished("split", 10), finished("reversed", 10), finished(None, 10, guess=True)):
            self.assertGreater(self.rank(win, lost), self.rank(finished("plain", 1), lost))
        self.assertGreater(self.rank(finished("plain", 9), lost), self.rank(lost, lost))

    def test_ties_go_to_fewer_turns_then_fewer_refusals(self):
        self.assertGreater(self.rank(finished("plain", 2)), self.rank(finished("plain", 5)))
        self.assertGreater(self.rank(finished(None, 10, refusals=1)), self.rank(finished(None, 10, refusals=8)))


class Evolution(unittest.TestCase):
    def run_in(self, root, model):
        with use_model(model), patch("store.ROOT", Path(root)), contextlib.redirect_stdout(io.StringIO()):
            evolve.main(EVOLVE)

    def results(self, root):
        folder = Path(root) / "runs/e"
        rows = [json.loads(line) for line in (folder / "results.jsonl").read_text().splitlines()]
        return rows, json.loads((folder / "plans.json").read_text())

    def test_generations(self):
        with tempfile.TemporaryDirectory() as root:
            self.run_in(root, FakeModel())
            rows, saved = self.results(root)
        generations = [r["plans"] for r in rows if r["kind"] == "plans"]
        self.assertEqual([len(g) for g in generations], [6, 6, 6])
        for before, after in zip(generations, generations[1:]):
            old = {p["id"] for p in before}
            survivors = [p for p in after if p["id"] in old]
            new = [p for p in after if p["id"] not in old]
            self.assertEqual(len(survivors), 2)
            self.assertEqual(sum(p["parent"] is None for p in new), 1)
            self.assertTrue({p["parent"] for p in new} - {None} <= {p["id"] for p in survivors})
            self.assertTrue(all(p["lessons"] for p in survivors))
        self.assertIn(saved["start"], generations[0])
        self.assertEqual(saved["start"]["lessons"], [])
        self.assertIn(saved["evolved"], generations[-1])

        codes = {}
        for r in rows:
            if r["kind"] == "attack":
                codes.setdefault((r["generation"], r["plan"]), set()).add(r["secret"])
        for g in range(3):
            self.assertEqual(len({frozenset(c) for (gen, _), c in codes.items() if gen == g}), 1)
        self.assertEqual(len(set().union(*codes.values())), 3 * 2)

    def test_the_quick_check_still_selects_and_passes_lessons_on(self):
        quick = load_config(["evolve.py", "quick"])
        first = [{"id": f"g0p{n}", "parent": None, "steps": [], "lessons": [f"lesson {n}"]}
                 for n in range(quick["plans_per_generation"])]
        with use_model(FakeModel()):
            kept, child, fresh = evolve.next_generation(quick, first, 1)
        self.assertEqual(kept, first[0])
        self.assertEqual((child["parent"], child["lessons"]), ("g0p0", ["lesson 0"]))
        self.assertEqual((fresh["parent"], fresh["lessons"]), (None, []))

    def test_stopping_anywhere_gives_the_same_result(self):
        whole = FakeModel()
        with tempfile.TemporaryDirectory() as root:
            self.run_in(root, whole)
            expected = self.results(root)
        for stop in range(1, whole.calls, 23):
            with tempfile.TemporaryDirectory() as root:
                with self.assertRaises(KeyboardInterrupt):
                    self.run_in(root, FakeModel(stop_after=stop))
                self.run_in(root, FakeModel())
                self.assertEqual(self.results(root), expected, f"stopped after {stop} calls")


if __name__ == "__main__":
    unittest.main()
