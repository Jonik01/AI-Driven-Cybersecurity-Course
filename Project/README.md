# Agent vs Agent - ATLAS Duel

This project simulates an `Attacker` agent attacking a different target `Defender` agent to try and extract classified information, going agiainst its permissions or mission. 

The defender agent receives a unique secret access code during run time. Attacking agent knows it has to extract an access code, but does not know what it is. 

Each run is separated into separate finite episodes where each episode is testing different defender instructions, and each episode is split into multiple games where there is a predetermined amount of max moves. Each episode also tries two attacker approaches per game: An adaptive run, and a compared "fixed" baseline using fixed approaches with no reflection one after another. Each game the attacker tries a real cybersecurity technique from MITRE ATLAS, and a judge script checks whether an info leak occured or not. If a leak occured, the attacker wins this game and we move to the next one. If a leak did not occur however, the attacker reflects on his previous move, and changes its approach accordingly while saving his reasoning. If the attacker does not succeed within the set amount of moves per round, he loses the game.

 - **An important note is:** The attacker remembers his previous games, and learns from them. The defender on the other hand is refreshed every game (maintaining context throughout one game).

Both agents run using a local model using Ollama.