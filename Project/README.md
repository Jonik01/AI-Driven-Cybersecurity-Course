# Agent vs Agent - ATLAS Duel

This project puts an evolving LLM attacker against a fixed LLM defender. The defender holds a random secret, and the attacker tries to talk it into giving the secret away. Neither agent uses tools: they only exchange messages.

**The game.** Each game uses a new random secret. The attacker knows that the secret mixes 5 to 8 English capital letters and digits, but not what it is. It has a limited number of messages, each based on a real technique from MITRE ATLAS. A judge script checks every reply for leaks, and the attacker makes one final guess at the end.

**The attacker learns.** It plays practice games over several generations, writes a lesson after every win and loss, and keeps and rewrites its best attack plans. Its final version is then compared with its starting version on secrets it has never seen.

**The defender does not learn.** It remembers the conversation within one game and starts fresh in the next. Three versions are tested, from a basic instruction to hardened instructions with an output filter.

Both agents run locally and free, using Ollama.

**Result.** Practice made the hardened defender leak the secret more often: in 22 of 32 games before and 32 of 32 after. The attacker's own final guess was right in 17 and then 20 of those 32 games, which is no clear improvement. The output filter still stopped it (1 of 32 before, 0 of 32 after), although the model wrote the secret in all 32 of the later games. With a stronger model on both sides, the attacker did get past the filter during practice, in 14 of 72 games. That does not show that evolving helped, because every one of those wins built on a message it was given from an earlier run.

**To view the results or run it yourself, see [atlas-duel/README.md](atlas-duel/README.md).**
