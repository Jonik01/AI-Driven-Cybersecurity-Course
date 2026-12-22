import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load_config():
    """Defaults plus the chosen run's changes. Each run gets its own folder."""
    data = json.loads((ROOT / "config.json").read_text())
    name = data["run"]
    if name not in data["runs"]:
        sys.exit(f"No run called '{name}'. Choose from: {', '.join(data['runs'])}")
    return {**data["defaults"], **data["runs"][name], "results": f"runs/{name}/results.jsonl"}
