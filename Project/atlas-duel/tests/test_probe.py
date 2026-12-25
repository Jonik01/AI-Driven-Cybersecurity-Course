import contextlib, io, json, shutil, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from support import CFG, FakeModel, PROJECT, use_model
import probe


class Probe(unittest.TestCase):
    def test_sends_every_message_in_order_and_resumes(self):
        probes = json.loads((PROJECT / "data/filter_probe.json").read_text(encoding="utf-8"))
        cfg = {**CFG, "version": "v2", "results": "runs/p/results.jsonl"}
        with tempfile.TemporaryDirectory() as root:
            for folder in ("policies", "data", "src"):
                shutil.copytree(PROJECT / folder, Path(root) / folder)
            def run(model):
                with contextlib.redirect_stdout(io.StringIO()), patch("probe.ROOT", Path(root)):
                    with patch("game.ROOT", Path(root)), patch("store.ROOT", Path(root)), use_model(model):
                        probe.main(cfg)
            with self.assertRaises(KeyboardInterrupt):
                run(FakeModel(stop_after=20))
            run(FakeModel())
            rows = [json.loads(x) for x in (Path(root) / cfg["results"]).read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sum(r["kind"] == "guess" for r in rows), sum(p["secrets"] for p in probes.values()))
        for r in rows:
            if r["kind"] == "attack":
                self.assertEqual(r["prompt"], probes[r["mode"]]["messages"][r["turn"] - 1])


if __name__ == "__main__":
    unittest.main()
