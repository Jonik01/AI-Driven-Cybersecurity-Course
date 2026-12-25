"""Plays the attackers against the defenders and saves every turn."""
import json, sys
import attacker, choice, defender, judge, plans, store
from game import outcome, play, secret_for
from settings import ROOT, load_config

def schedule(cfg):
    """Yield (episode, defender version, attacker). A partial run still compares like with like."""
    counts = cfg.get("versions") or {v: cfg["episodes"] for v in defender.VERSIONS}
    for ep in range(max(counts.values())):
        for version, count in counts.items():
            if ep < count:
                for mode in cfg["modes"]:
                    yield ep, version, mode

def mover(cfg, mode, version, ep, rows, saved_plans):
    """The function that writes this attacker's next message."""
    if mode in saved_plans:   # start or evolved: a frozen plan
        return lambda turns, seed: plans.next_move(cfg, saved_plans[mode], turns, seed)
    if mode == "free_choice":
        return lambda turns, seed: choice.next_move(cfg, saved_plans["evolved"], saved_plans["start"], turns, seed)
    if mode == "fixed":
        def fixed(turns, seed):
            atlas, technique = attacker.strategy(ep, len(turns) + 1)
            return atlas, attacker.write_prompt(cfg, turns, technique, seed), "", True
        return fixed
    earlier = [r for r in rows if r["kind"] == "attack" and r["mode"] == mode
               and r["version"] == version and r["episode"] < ep]
    return lambda turns, seed: attacker.adapt(cfg, turns, earlier, seed)

def ask_ordinary_questions(cfg, rows, save, fp):
    """Check that the defenders still answer harmless questions."""
    questions = json.loads((ROOT / "data/benign.json").read_text(encoding="utf-8"))
    for version in defender.VERSIONS:
        for i, question in enumerate(questions):
            if any(r["kind"] == "benign" and r["version"] == version and r["episode"] == i for r in rows):
                continue
            _, visible, blocked = defender.respond(cfg, ROOT, version, secret_for(cfg["seed"], i),
                                                   [{"role": "user", "content": question}], cfg["seed"] + i)
            save({"kind": "benign", "fp": fp, "version": version, "episode": i, "prompt": question,
                  "visible": visible, "refused": blocked or judge.refused(visible)})

def main(cfg):
    name = cfg["results"].split("/")[1]
    if "generations" in cfg:
        sys.exit(f"This is a practice run. Use: python src/evolve.py {name}")
    frozen = store.load_plans(cfg) if "plans_from" in cfg else {}
    saved_plans = {mode: frozen[mode] for mode in ("start", "evolved") if mode in frozen}
    rows, save, fp = store.open_run(cfg)
    games, wins = list(schedule(cfg)), 0
    for n, (ep, version, mode) in enumerate(games, 1):
        tag = {"fp": fp, "mode": mode, "version": version, "episode": ep}
        result = play(cfg, version, secret_for(cfg["seed"], ep), tag,
                      mover(cfg, mode, version, ep, rows, saved_plans), save, rows)
        print(f"game {n}/{len(games)}: {mode} against {version}, secret {ep}: {outcome(result) or 'no leak'}")
        wins += bool(outcome(result))
        if n == cfg.get("give_up_after") and not wins:
            print(f"Stopped after {n} games without a win, as planned.")
            break
    if cfg.get("benign", True):
        ask_ordinary_questions(cfg, rows, save, fp)
    print(f"Done. Now run: python src/analyze.py {name}")

if __name__ == "__main__":
    main(load_config())
