import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load_config(argv=None):
    """Defaults plus the chosen run's changes. Each run gets its own folder.

    The run is the first command-line argument, or "run" in config.json if there is none.
    """
    argv = sys.argv if argv is None else argv
    data = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    name = argv[1] if len(argv) > 1 else data["run"]
    if name not in data["runs"]:
        sys.exit(f"No run called '{name}'. Choose from: {', '.join(data['runs'])}")
    return {**data["defaults"], **data["runs"][name], "results": f"runs/{name}/results.jsonl"}
