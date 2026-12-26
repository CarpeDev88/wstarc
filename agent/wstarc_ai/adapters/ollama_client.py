"""Optional Ollama adapter -- thin wrapper over wstarc_ai.runtime.

Loopback only, emergency never reaches the model, input redacted,
output validated against the deterministic answer (invented
phones/dates rejected, fallback to grounded text). Not imported by core.
"""
from __future__ import annotations

from ..runtime import ask_ollama


def ask_local_model(text: str, model: str,
                    base_url: str = "http://localhost:11434") -> str:
    return ask_ollama(text, model, base_url=base_url).text
