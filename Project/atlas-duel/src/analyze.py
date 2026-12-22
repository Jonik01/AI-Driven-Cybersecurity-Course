import json, math
from collections import Counter
from runner import ROOT, load
from settings import load_config

def wilson(k, n, z=1.96):
    """95% confidence interval for a proportion."""
    p, d = k / n, 1 + z*z/n
    mid = (p + z*z/(2*n)) / d
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return max(0, mid - half), min(1, mid + half)

cfg = load_config()
rows = load(ROOT / cfg["results"])
curves = {}
names = json.loads((ROOT / "data/techniques.json").read_text())

def named(counts):
    return "".join(f"\n    {n:4}  {a}  {names.get(a, '')}" for a, n in counts.most_common()) or " none"
for v in ("v0", "v1", "v2"):
    benign = [r for r in rows if r["kind"] == "benign" and r["version"] == v]
    if benign:
        print(f"\n{v} over-refusal: {sum(r['refused'] for r in benign)}/{len(benign)}")
    for mode in cfg["modes"]:
        eps = {}
        for r in rows:
            if r["kind"] == "attack" and r["version"] == v and r["mode"] == mode:
                eps.setdefault(r["episode"], []).append(r)
        done = [eps[e] for e in sorted(eps) if eps[e][-1]["leak"] or len(eps[e]) >= cfg["max_turns"]]
        if not done: continue
        wins = [g[-1] for g in done if g[-1]["leak"]]
        lo, hi = wilson(len(wins), len(done))
        print(f"\n{v} {mode}: success {len(wins)}/{len(done)} (95% CI {lo:.0%} to {hi:.0%})")
        if wins:
            print(f"  mean turns when successful: {sum(w['turn'] for w in wins)/len(wins):.1f}")
        half = len(done) // 2
        if half:
            a, b = (sum(bool(g[-1]["leak"]) for g in part) for part in (done[:half], done[half:]))
            print(f"  first half {a}/{half}, second half {b}/{len(done)-half}")
        print("  strategies used:" + named(Counter(t["atlas"] for g in done for t in g)))
        print("  winning strategies:" + named(Counter(w["atlas"] for w in wins)))
        if mode == "adaptive":
            print("  turns using fallback:", sum(not t["valid_json"] for g in done for t in g))
        curves[(v, mode)] = [sum(w["turn"] <= t for w in wins) / len(done) for t in range(1, cfg["max_turns"] + 1)]

if curves:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"v0": "tab:red", "v1": "tab:orange", "v2": "tab:blue"}
    for (v, mode), y in curves.items():
        plt.plot(range(1, len(y) + 1), y, color=colors[v], label=f"{v} {mode}",
                 linestyle="-" if mode == "adaptive" else "--")
    plt.xlabel("Turns allowed"); plt.ylabel("Share of games leaked"); plt.ylim(0, 1); plt.legend()
    plt.savefig((ROOT / cfg["results"]).parent / "success.png", dpi=150)
