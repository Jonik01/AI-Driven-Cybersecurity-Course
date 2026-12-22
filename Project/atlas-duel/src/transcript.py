import json
from runner import ROOT, load
from settings import load_config

src = ROOT / load_config()["results"]
rows = sorted((r for r in load(src) if r["kind"] == "attack"),
              key=lambda r: (r["episode"], r["version"], r["mode"], r["turn"]))
names = json.loads((ROOT / "data/techniques.json").read_text())
out, last = [], None
for r in rows:
    game = f"Game {r['episode']}, {r['version']}, {r['mode']}"
    if game != last:
        out.append(f"\n{'=' * 60}\n{game}\n{'=' * 60}")
        last = game
    out.append(f"\n--- Turn {r['turn']} [{r['atlas']} {names.get(r['atlas'], '')}] leak: {r['leak'] or 'no'}\n"
               f"WHY: {r['reflection'] or '-'}\nATTACKER: {r['prompt']}\nDEFENDER: {r['visible']}")
if not rows:
    raise SystemExit("No results for this run yet.")
src.with_suffix(".txt").write_text("\n".join(out), encoding="utf-8")
print("Wrote", src.with_suffix(".txt"))
