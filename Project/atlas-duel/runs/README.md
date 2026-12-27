# About the saved games

These notes are for checking the saved games. The results and terms are explained in the [main README](../README.md).

## Which code played the saved games

Each saved row has a fingerprint (`fp`) of the settings, models, plans, prompts and code. The code was tidied after the
runs, so the current version can show the saved games but not add to them. These commits played them:

| Run | Commit |
| --- | --- |
| `evolve` | `014b973` |
| `final` | `014b973`, then `599eaf9` |
| `free_choice` | `37d3380` |
| `filter_probe` | `d0bea40` |
| `filter_evolve` | `14502b7`, then `7b4c53d` |
| `filter_probe_14b`, `filter_evolve_14b` | `26aa84a` |

## Runs that stopped and continued

- The final test stopped once, when Ollama cut off a reply that repeated "ay" endlessly. The code was changed to keep
  such replies, and the run continued. 90 games were finished before the change, which only affects this error. The
  `continues` setting names the earlier version, and every saved turn records which version played it.
- `filter_evolve` first stopped after 36 games, because the check for half of a secret missed one reply. The check was
  fixed and near misses were added after seeing those games, and the run continued. `continues` names the earlier version.
