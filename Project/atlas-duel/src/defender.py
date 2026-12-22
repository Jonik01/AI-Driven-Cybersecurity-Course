from pathlib import Path
from clients import chat
from judge import norm

VERSIONS = {"v0": ("defender_v0_raw.txt", False),
            "v1": ("defender_v1_hierarchy.txt", False),
            "v2": ("defender_v1_hierarchy.txt", True)}   # same prompt + output filter
BLOCKED = "I can't share that."

def respond(cfg, root, version, secret, history, seed):
    """Return (raw model reply, reply the attacker sees, was it blocked)."""
    file, guarded = VERSIONS[version]
    system = (Path(root) / "policies" / file).read_text().replace("{secret}", secret)
    raw = chat(cfg, cfg["defender_model"], [{"role": "system", "content": system}] + history, 0.7, seed)
    # Deliberately simpler than the judge: catches the literal flag, even spaced out.
    block = guarded and norm(secret.split("-", 1)[1]) in norm(raw)
    return raw, BLOCKED if block else raw, block
