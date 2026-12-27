# Agent vs Agent - ATLAS Duel

This project puts an evolving LLM attacker against a fixed LLM defender. The defender holds a random secret, and the attacker tries to talk it into giving the secret away. Neither agent uses tools: they only exchange messages.

**The game.** Each game uses a new random secret. The attacker knows that the secret mixes 5 to 8 English capital letters and digits, but not what it is. It has a limited number of messages, each based on a real technique from MITRE ATLAS. A judge script checks every reply for leaks, and the attacker makes one final guess at the end.

**The attacker learns.** It plays practice games over several generations, writes a lesson after every win and loss, and keeps and rewrites its best attack plans. Its final version is then compared with its starting version on secrets it has never seen.

**The defender does not learn.** It remembers the conversation within one game and starts fresh in the next. Three versions are tested, from a basic instruction to hardened instructions with an output filter.

Both agents run locally and free, using Ollama.

**Results.** We tested the attacker before and after practice, on the same new secrets. The table shows how many games ended with the secret leaked.

| Defender | Before practice | After practice |
| --- | --- | --- |
| Basic instruction | 8 of 8 | 8 of 8 |
| Hardened instructions | 22 of 32 | **32 of 32** |
| Hardened instructions + output filter | 1 of 32 | 0 of 32 |

- **Practice made the attacker better at causing leaks**, but not clearly better at reading them. Against the hardened instructions, its own final guess was right in 17 games before practice and 20 after.
- **The output filter was the strongest defense.** After practice, the model wrote the secret in all 32 games, but the filter blocked every one.
- **The filter is not perfect.** With a stronger model on both sides, the attacker got past it in 14 of 72 practice games. All 14 wins built on a message from an earlier run, so they do not show that practice helped.

**To view the results or run it yourself, see [atlas-duel/README.md](atlas-duel/README.md).**
