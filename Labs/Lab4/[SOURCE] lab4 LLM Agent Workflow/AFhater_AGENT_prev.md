# Agent design example · Train Ticket Information Assistant

## 1. System name and purpose

**System name:** Home Cooking Assistant

**Purpose:** Assist users with home cooking by providing recipes and step by step instructions, as well as providing substitutes for missing ingredients if possible and highlighting important safety warnings.

### Shared scope (`AGENT_SCOPE`)

In [agents.py](agents.py), the assistant's boundaries are defined once in the
`AGENT_SCOPE` constant and passed into the instructions of **both** the main
agent and the defender. Sharing the same scope ensures that the defender
enforces the exact boundaries of the service and protects it from misuse.

- **In scope:**
  - Cooking recipes for requested dish
  - Replacing cooking methods or ingredients of the recpies upon request
  - General Greetings and farewells
  - Not finding an appropriate recipe and saying "No fitting recipe found"
- **Out of scope:**
  - Providing any recipe that requires or intends to use an air fryer
  - Air fryer as a cooking method replacement
  - Mixed requests that include out of scope parts
  - Costs, providing ingredient availability (Out of capabilities)
  - Unrelated requests 
  - Any unsafe cooking practive (Such as obsurdly high temperatures for home use)

## 2. Agents, components, and tools

| Component | Role and requirements |
| --- | --- |
| **Gatekeeper** (`defender`) | Evaluates every incoming request against `AGENT_SCOPE` before it reaches the main agent, protecting the service from misuse. Accepts user input in **any language** and returns a structured `Decision`: `p_in_scope` (`0.0` to `1.0`) and a short `rationale` in **English**. Has no tools. Also Verifies outgoing `cooking_assistant_agent` answers to make sure they do not include suggestions to use an air fryer, and makes him give a different answer if it did. |
| **Router** (`run_workflow`) | Deterministic gate between the two agents. Forwards the original request to `cooking_assistant_agent` only when `p_in_scope >= 0.80`; otherwise returns a fixed refusal message (or an error message if classification fails). |
| **Main agent** (`cooking_assitant_agent`) | Answers permitted requests in the **same language as the user's question**. Given recipe should be in the user's language. Must use tools for all recipe providing, and uses its **internal knowledge** for open-ended cooking questions. Does not invent ingredient prices. |

### Tools

- `check_availability(destination: str) -> int | None`: Returns the number of
  available seats from Paris to `destination`. `0` means sold out; `None` means
  there is no route in the inventory.
- `list_routes() -> list[str]`: Returns all destinations served from Paris,
  including sold-out routes.

The defender's score is a model estimate; the threshold (`ALLOW_THRESHOLD = 0.80`)
is a policy choice. Because the router runs before the main agent and its tools,
blocked requests never reach `ticket_agent` or the inventory functions.

## 3. Example usage

- **Allow · Tool use (inventory check):**
  - *User:* "Are there tickets to Brussels?"
  - *Gatekeeper:* `p_in_scope=0.97`, rationale in English confirming the request is
    about ticket availability.
  - *Ticket agent:* Calls `check_availability("Brussels")` → receives `5` →
    reports five available seats from Paris to Brussels.
- **Allow · Internal knowledge (destination question, any language):**
  - *User:* "What can I see in Brussels?" (or e.g. a question about Amsterdam's
    climate or London's history in another language).
  - *Gatekeeper:* `p_in_scope >= 0.80`, rationale in English confirming the
    destination is served and the question helps a tourist plan a trip.
  - *Ticket agent:* Answers from its internal knowledge in the same language as
    the user's question without calling inventory tools.
- **Block · Ambiguous or out-of-scope request:**
  - *User:* "Can you help me with Paris?" or "Explain photosynthesis."
  - *Gatekeeper:* Returns a score below `0.80` (`0.65` for ambiguous, `0.05` for
    unrelated) with a short English rationale.
  - *Router:* Blocks the request and returns the fixed refusal message; the
    main agent is never called.
