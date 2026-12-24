"""Saves each run as it goes, so that a stopped run can continue where it left off."""
import hashlib, json, sys
from pathlib import Path
from clients import check_models
from settings import ROOT

NOT_PART_OF_THE_GAME = ("analyze.py", "transcript.py")
MAY_CHANGE = ("ollama_url", "episodes", "results", "continues")

def load(path):
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass   # half-written line from a crash; that step is redone
    return rows

def plans_path(run):
    return ROOT / "runs" / run / "plans.json"

def load_plans(cfg):
    """The frozen plans a final test uses, as {"start": plan, "evolved": plan}."""
    run = cfg["plans_from"]
    if not plans_path(run).exists():
        sys.exit(f"No plans from the run '{run}' yet. Run this first: python src/evolve.py {run}")
    return json.loads(plans_path(run).read_text(encoding="utf-8"))

def fingerprint(cfg, models):
    """Changes if the settings, models, plans, prompts or code change, so results never get mixed."""
    h = hashlib.sha256()
    h.update(json.dumps([{k: v for k, v in cfg.items() if k not in MAY_CHANGE}, models], sort_keys=True).encode())
    files = [*ROOT.glob("policies/*.txt"), *ROOT.glob("src/*.py"), ROOT / "data/benign.json"]
    if "plans_from" in cfg:
        files.append(plans_path(cfg["plans_from"]))
    for path in sorted(files):
        if path.name not in NOT_PART_OF_THE_GAME and path.exists():
            h.update(path.read_bytes().replace(b"\r\n", b"\n"))   # git may change line endings on Windows
    return h.hexdigest()[:10]

def open_run(cfg):
    """Return (rows saved so far, function that saves a new row, fingerprint)."""
    path = ROOT / cfg["results"]
    used = check_models(cfg)
    fp = fingerprint(cfg, used["models"])
    rows = load(path)
    if any(r["fp"] not in (fp, cfg.get("continues")) for r in rows):   # "continues" names an accepted older version
        sys.exit(f"The settings, models, plans or code changed since {cfg['results']} was started. "
                 "Add a new run name in config.json, or delete that folder to start over.")
    path.parent.mkdir(parents=True, exist_ok=True)
    (path.parent / "config_used.json").write_text(json.dumps({**cfg, **used}, indent=2), encoding="utf-8")
    if path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n"):
        with path.open("a", encoding="utf-8") as f:
            f.write("\n")

    def save(row):
        rows.append(row)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    return rows, save, fp
