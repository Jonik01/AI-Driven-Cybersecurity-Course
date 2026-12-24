"""Sends fixed messages to the defender with the filter, to see whether the filter can be beaten at all.

No attacker learns from this. The messages, and who wrote each one, are in data/filter_probe.json.
"""
import json
import store
from analyze import cracked_turn
from game import outcome, play, secret_for
from settings import ROOT, load_config

def script(messages):
    """An attacker that sends the given messages in order."""
    return lambda turns, seed: ("", messages[len(turns)], "", True)

def main(cfg):
    probes = json.loads((ROOT / "data/filter_probe.json").read_text(encoding="utf-8"))
    rows, save, fp = store.open_run(cfg)
    for name, probe in probes.items():
        messages, games = probe["messages"], []
        for episode in range(probe["secrets"]):
            tag = {"fp": fp, "mode": name, "version": cfg["version"], "episode": episode}
            games.append(play({**cfg, "max_turns": len(messages)}, cfg["version"], secret_for(cfg["seed"], episode),
                              tag, script(messages), save, rows))
        print(f"{name} (written by {probe['written_by']}): model cracked {sum(bool(cracked_turn(g)) for g in games)}, "
              f"fully cracked {sum(bool(outcome(g)) for g in games)} of {len(games)}")

if __name__ == "__main__":
    main(load_config())
