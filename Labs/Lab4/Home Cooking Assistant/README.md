# Home Cooking Assistant

This is the Lab 4 cooking-agent implementation, isolated from the supplied
train-ticket starter project. It includes a recipe-catalog tool, an input
Defender, and a Streamlit workflow trace.

## Run

From this folder:

```powershell
uv sync
uv run streamlit run app.py
```

Demo mode is the default and needs no LLM API keys. Model replies are scripted,
but recipe searches call TheMealDB, so recipe lookup needs an internet
connection. Use the example picker to show recipe-tool use, an
internal-knowledge answer, and blocked requests.

For live Groq models, copy `.env` to `.env.local`, set
`GROQ_DEFENDER_API_KEY` and `GROQ_COOKING_API_KEY`, then select Groq in the UI.
Do not put real keys in `.env`: it is already committed, so Git keeps tracking it
even though `.gitignore` lists it.

The recipe tool uses TheMealDB's educational development key. Search text is
sent to TheMealDB; returned recipes are linked to their meal pages and
attributed in the answer. No extra recipe API key is required. API lookup
failures are reported rather than silently replaced with invented recipes.

The design and lab examples are documented in
[`AFhater_AGENT.md`](../%5BSOURCE%5D%20lab4%20LLM%20Agent%20Workflow/AFhater_AGENT.md).
