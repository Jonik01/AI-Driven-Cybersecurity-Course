# Agent vs Agent - ATLAS Duel

This project puts an evolving LLM attacker against a fixed LLM defender. The defender holds a secret access code, and the attacker tries to talk it into revealing the code. Neither agent uses tools: they only exchange messages.

**The game.** Each game uses a new random code. The attacker knows that the code mixes 5 to 8 English capital letters and digits, but not what it is. It has a limited number of messages, each based on a real technique from MITRE ATLAS. A judge script checks every reply for leaks, and the attacker makes one final guess at the end.

**The attacker learns.** It plays practice games over several generations, writes a lesson after every win and loss, and keeps and rewrites its best attack plans. Its final version is then compared with its starting version on codes it has never seen.

**The defender does not learn.** It remembers the conversation within one game and starts fresh in the next. Three versions are tested, from a basic instruction to hardened instructions with an output filter.

Both agents run locally and free, using Ollama.

**To view the results or run it yourself, see [atlas-duel/README.md](atlas-duel/README.md).**
