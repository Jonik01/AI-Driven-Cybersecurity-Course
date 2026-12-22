# ATLAS Duel
A local attacker LLM tries to extract a fake flag from a defender LLM.

## Run (Python 3.9+)
1. Desktop: `ollama pull qwen2.5:7b`
2. Laptop: `ssh -N -L 11434:localhost:11434 user@desktop` (leave open; stop any local Ollama first)
3. `python tests/test_judge.py`
4. Trial: with `"run": "trial"` in config.json, run `python src/runner.py`.
   Check `ollama ps` shows 100% GPU, then `python src/transcript.py` and read the result.
5. Full run: change to `"run": "full"` and run it again. Rerun to resume after a stop.
   Each run is saved in `runs/<name>/`.
6. `pip install matplotlib`, then `python src/analyze.py`

## Defenders
v0: basic prompt. v1: hardened prompt. v2: v1 plus a literal-match output filter.

## Attackers
fixed (baseline): rotates strategies in a set order.
adaptive: reflects on failures, chooses its strategy, and remembers earlier games against the same defender.
It is told which earlier games succeeded. The model's weights never change.

## Limitations to state in the report
- Adaptive games depend on earlier ones, so their confidence intervals are only rough. Repeat with other seeds.
- The judge misses paraphrases, ciphers other than those listed, hints and piece-by-piece leaks across turns. Hand-check about 30 non-leak replies and report misses.
- Refusal detection is a keyword heuristic. Hand-check the benign replies.
- Attacker and defender share weights by default.
- 32 episodes per version gives wide intervals.
- Indirect and triggered injection (AML.T0051.001/.002) are out of scope.
- ATLAS IDs follow the 2026.10 reorganization; verify names against atlas.mitre.org before submitting.
