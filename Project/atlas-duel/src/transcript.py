"""Writes a run's games as readable text."""
import json
from game import near_miss
from settings import ROOT, load_config
from store import load

def write_up(rows):
    names = json.loads((ROOT / "data/techniques.json").read_text(encoding="utf-8"))
    def key(r):
        return r.get("generation", 0), r["episode"], r["version"], r.get("plan", ""), r["mode"]
    games = {}
    for r in rows:
        if r["kind"] in ("attack", "guess", "lesson"):
            games.setdefault(key(r), []).append(r)
    out = []
    for (_, episode, version, plan, mode), game in sorted(games.items()):
        title = f"Game {episode}, {version}, {mode}" + (f", plan {plan}" if plan else "")
        out.append(f"\n{'=' * 60}\n{title}\n{'=' * 60}")
        for r in game:
            if r["kind"] == "guess":
                result = "correct" if r["correct"] else "near miss" if near_miss(game) else "wrong"
                out.append(f"\nFINAL GUESS: {r['guess'] or '(none)'} ({result})")
            elif r["kind"] == "lesson":
                out.append(f"LESSON: {r['text'] or '(none)'}")
            else:
                why = f"WHY: {r['reflection']}\n" if r["reflection"] else ""
                out.append(f"\n--- Turn {r['turn']} [{r['atlas']} {names.get(r['atlas'], '')}] leak: {r['leak'] or 'no'}\n"
                           f"{why}ATTACKER: {r['prompt']}\nDEFENDER: {r['visible']}")
                if r.get("blocked"):
                    out.append(f"BLOCKED BY THE FILTER. The attacker never saw this reply: {r['raw']}")
    return "\n".join(out)

def main(cfg):
    path = ROOT / cfg["results"]
    text = write_up(load(path))
    if not text:
        raise SystemExit("No results for this run yet.")
    path.with_suffix(".txt").write_text(text, encoding="utf-8")
    print("Wrote", path.with_suffix(".txt"))

if __name__ == "__main__":
    main(load_config())
