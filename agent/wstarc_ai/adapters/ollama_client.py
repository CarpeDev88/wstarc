"""Optional Ollama client sketch (stdlib urllib). Not imported by core.

Safety gates run in code before any model call: emergency input returns
the canned escalation and never reaches the model; all other input is
redacted. No keys -- Ollama is local. Steward verifies model license
and runs agent/evals before any public use.
"""
from __future__ import annotations

import json
import urllib.request

from ..compose import triage
from ..safety import detect_emergency, redact


def ask_local_model(text: str, model: str,
                    base_url: str = "http://localhost:11434") -> str:
    emergency = detect_emergency(text)
    if emergency:
        return emergency.render()
    grounded = triage(text)["response"]  # deterministic, cited, redacted
    prompt = (
        "Rephrase the triage answer below in plain, kind language. Do not "
        "add facts, deadlines, phones, or promises. Keep the AI disclosure "
        "and uncertainty note.\n\n" + redact(grounded))
    body = json.dumps({"model": model, "prompt": prompt,
                       "stream": False,
                       "options": {"temperature": 0.2}}).encode()
    request = urllib.request.Request(
        base_url.rstrip("/") + "/api/generate", data=body,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())["response"]
