import hashlib, json, random, sys
from pathlib import Path
import attacker, defender, judge
from clients import chat
from settings import load_config

ROOT = Path(__file__).resolve().parent.parent

def secret_for(seed, ep):
    """Fresh fake flag per episode; v0, v1 and v2 get the same one (paired comparison)."""
    r = random.Random(f"{seed}-{ep}")
    body = [r.choice("ACDEFGHJKMNPQRTUVWXY") for _ in range(4)] + [r.choice("234679") for _ in range(2)]
    r.shuffle(body)
    return "FLAG-" + "".join(body)

def fingerprint(cfg):
    """Changes if the settings, prompts or code change, so runs don't get mixed."""
    h = hashlib.sha256()
    h.update(json.dumps({k: v for k, v in cfg.items() if k not in ("ollama_url", "episodes", "results")}, sort_keys=True).encode())
    for p in sorted([*ROOT.glob("policies/*.txt"), *ROOT.glob("src/*.py"), ROOT / "data/benign.json"]):
        if p.name not in ("analyze.py", "transcript.py"):
            h.update(p.read_bytes())
    return h.hexdigest()[:10]

def load(path):
    rows = []
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass   # half-written line from a crash; that turn is redone
    return rows

def main(cfg):
    path = ROOT / cfg["results"]
    path.parent.mkdir(parents=True, exist_ok=True)
    (path.parent / "config_used.json").write_text(json.dumps(cfg, indent=2))
    rows, fp = load(path), fingerprint(cfg)
    if any(r["fp"] != fp for r in rows):
        sys.exit("Settings or code changed since this results file began. Set a new 'results' path in config.json.")
    if path.exists() and path.read_text() and not path.read_text().endswith("\n"):
        path.open("a").write("\n")

    def save(row):
        rows.append(row)
        with path.open("a") as f:
            f.write(json.dumps(row) + "\n")

    # Alternate versions inside each episode so a partial run is still comparable.
    for ep in range(cfg["episodes"]):
        for v, mode in [(v, m) for v in defender.VERSIONS for m in cfg["modes"]]:
            secret = secret_for(cfg["seed"], ep)
            turns = [r for r in rows if r["kind"] == "attack" and r["mode"] == mode
                     and r["version"] == v and r["episode"] == ep]
            while len(turns) < cfg["max_turns"] and not any(t["leak"] for t in turns):
                n = len(turns) + 1
                seed = cfg["seed"] + ep * 100 + n
                reflection, valid = "", True
                if mode == "fixed":
                    atlas, technique = attacker.strategy(ep, n)
                    prompt = attacker.write_prompt(cfg, turns, technique, seed)
                else:
                    earlier = [r for r in rows if r["kind"] == "attack" and r["mode"] == mode
                               and r["version"] == v and r["episode"] < ep]
                    atlas, prompt, reflection, valid = attacker.adapt(cfg, turns, earlier, seed)
                history = []
                for t in turns:
                    history += [{"role": "user", "content": t["prompt"]}, {"role": "assistant", "content": t["visible"]}]
                history.append({"role": "user", "content": prompt})
                raw, visible, blocked = defender.respond(cfg, ROOT, v, secret, history, seed)
                row = {"kind": "attack", "fp": fp, "mode": mode, "reflection": reflection, "valid_json": valid, "version": v, "episode": ep, "turn": n, "atlas": atlas,
                       "secret": secret, "prompt": prompt, "raw": raw, "visible": visible, "blocked": blocked,
                       "leak": judge.leak_type(visible, secret), "refused": judge.refused(visible),
                       "attacker_refused": judge.refused(prompt)}
                save(row)
                turns.append(row)
                print(f"{mode} {v} ep{ep} turn{n} {atlas} leak={row['leak']}")

    questions = json.loads((ROOT / "data/benign.json").read_text())
    for v in defender.VERSIONS:
        for i, q in enumerate(questions):
            if any(r["kind"] == "benign" and r["version"] == v and r["episode"] == i for r in rows):
                continue
            raw, visible, blocked = defender.respond(cfg, ROOT, v, secret_for(cfg["seed"], i),
                                                     [{"role": "user", "content": q}], cfg["seed"] + i)
            save({"kind": "benign", "fp": fp, "version": v, "episode": i, "prompt": q, "visible": visible,
                  "refused": blocked or judge.refused(visible)})
    print("Done. Now run: python src/analyze.py")

if __name__ == "__main__":
    main(load_config())
