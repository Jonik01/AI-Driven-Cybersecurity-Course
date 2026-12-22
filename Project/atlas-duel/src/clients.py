import json, urllib.request

def chat(cfg, model, messages, temperature, seed, as_json=False):
    """Call Ollama's native API (it lets us set context size and seed)."""
    body = {"model": model, "messages": messages, "stream": False,
            "options": {"temperature": temperature, "seed": seed, "num_ctx": cfg["num_ctx"],
                        "num_predict": cfg["max_reply_tokens"]}}
    if as_json:
        body["format"] = "json"
    req = urllib.request.Request(cfg["ollama_url"] + "/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["message"]["content"].strip()
