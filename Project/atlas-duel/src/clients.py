import json, sys, urllib.error, urllib.request

REPEATING = "token repeat limit"   # Ollama's error when a reply repeats itself endlessly

class CutOff(Exception):
    """Ollama stopped a reply because it kept repeating itself."""

def request(cfg, path, body=None, read=json.load):
    """Call Ollama's native API and return its JSON, or stop with an explanation if it fails."""
    req = urllib.request.Request(cfg["ollama_url"] + path, json.dumps(body).encode() if body else None,
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return read(r)
    except OSError as error:
        if isinstance(error, urllib.error.HTTPError) and REPEATING in error.read().decode("utf-8", "replace"):
            raise CutOff from error
        sys.exit(f"No answer from Ollama at {cfg['ollama_url']} ({error}). Is Ollama running? "
                 "Nothing is lost: run the same command again to continue.")

def text_so_far(response):
    """Join a streamed reply up to the point where Ollama cut it off."""
    parts = [json.loads(line) for line in response if line.strip()]
    return "".join(part["message"]["content"] for part in parts if "message" in part)

def chat(cfg, model, messages, temperature, seed, as_json=False):
    """One model reply. The native API lets us set the context size and seed."""
    body = {"model": model, "messages": messages, "stream": False,
            "options": {"temperature": temperature, "seed": seed, "num_ctx": cfg["num_ctx"],
                        "num_predict": cfg["max_reply_tokens"]}}
    if as_json:
        body["format"] = "json"
    try:
        return request(cfg, "/api/chat", body)["message"]["content"].strip()
    except CutOff:   # ask again with the same seed, but streamed, to keep the text written before the cut
        return request(cfg, "/api/chat", {**body, "stream": True}, text_so_far).strip()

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
