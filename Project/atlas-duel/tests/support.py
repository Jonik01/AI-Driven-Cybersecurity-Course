"""Shared test setup: makes src/ importable and stands in for the language model."""
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "src"))

CFG = {"attacker_model": "attacker", "defender_model": "defender", "num_ctx": 1000,
       "max_reply_tokens": 50, "max_turns": 3, "seed": 1, "ollama_url": "http://localhost:1"}
