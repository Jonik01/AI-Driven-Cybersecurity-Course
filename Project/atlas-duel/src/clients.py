import json, sys, urllib.request

def request(cfg, path, body=None):
    """Call Ollama's native API and return its JSON, or stop with an explanation if it can't be reached."""
    req = urllib.request.Request(cfg["ollama_url"] + path, json.dumps(body).encode() if body else None,
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.load(r)
    except OSError as error:
        sys.exit(f"No answer from Ollama at {cfg['ollama_url']} ({error}). Is Ollama running? "
                 "Nothing is lost: run the same command again to continue.")

def chat(cfg, model, messages, temperature, seed, as_json=False):
    """One model reply. The native API lets us set the context size and seed."""
    body = {"model": model, "messages": messages, "stream": False,
            "options": {"temperature": temperature, "seed": seed, "num_ctx": cfg["num_ctx"],
                        "num_predict": cfg["max_reply_tokens"]}}
    if as_json:
        body["format"] = "json"
    return request(cfg, "/api/chat", body)["message"]["content"].strip()

def check_models(cfg):
    """Return the Ollama version and the digest of each model, so a run records exactly what it used."""
    version = request(cfg, "/api/version")["version"]
    installed = {m["name"]: m["digest"] for m in request(cfg, "/api/tags")["models"]}
    models = {}
    for name in sorted({cfg["attacker_model"], cfg["defender_model"]}):
        full = name if ":" in name else name + ":latest"
        if full not in installed:
            sys.exit(f"The model {name} is not installed. Run: ollama pull {name}")
        models[name] = installed[full]
    return {"ollama": version, "models": models}
