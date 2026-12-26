"""Optional model runtime, guarded. Core never imports this module.

Rules (expert-learning 09): deterministic gates first; model is an
instrument; Ollama loopback only (its local API is unauthenticated --
never expose 0.0.0.0); model output is validated against the grounded
deterministic answer and rejected if it invents phones/dates/claims;
LangGraph human interrupt before any send. No keys, no telemetry.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass

from .compose import triage
from .policy import safe_context, validate_proposal
from .safety import detect_emergency, redact

_LOOPBACK = {"localhost", "127.0.0.1", "::1"}
_PHONE = re.compile(r"(?<!\d)(?:\+?1[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]\d{3}[ .-]\d{4}(?!\d)|\b911\b|\b988\b|\b211\b")
_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}/\d{4}\b")


@dataclass
class RuntimeResult:
    text: str
    used_model: bool
    rejected_reason: str = ""
    audit_hash: str = ""


def _audit(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:16]


def validate_model_output(grounded: str, candidate: str) -> list[str]:
    """Reject rephrasing that invents phones/dates or drops disclosure."""
    reasons = []
    for label, pattern in (("phone", _PHONE), ("date", _DATE)):
        invented = set(pattern.findall(candidate)) - set(pattern.findall(grounded))
        if invented:
            reasons.append(f"invented {label}(s): {sorted(invented)}")
    decision = validate_proposal(candidate, channel="public")
    # Disclosure may be rephrased; require AI + WSTARC + advice label.
    reasons.extend(r for r in decision.reasons
                   if "emergency" not in r)
    return reasons


def ask_ollama(text: str, model: str,
               base_url: str = "http://localhost:11434",
               timeout: int = 60) -> RuntimeResult:
    """Rephrase the deterministic answer via a local model, or fall back.

    Any failure -- non-loopback URL, emergency input, network error,
    invented facts -- returns the deterministic answer unchanged.
    """
    emergency = detect_emergency(text)
    if emergency:
        return RuntimeResult(emergency.render(), False,
                             "emergency: model never consulted",
                             _audit(text, "emergency"))
    grounded = triage(text)["response"]
    host = urllib.parse.urlparse(base_url).hostname or ""
    if host not in _LOOPBACK:
        return RuntimeResult(grounded, False,
                             f"refused non-loopback Ollama URL host {host!r}",
                             _audit(text, grounded))
    prompt = ("Rephrase in plain, kind language. Add no facts, deadlines, "
              "phones, or promises. Keep AI disclosure, uncertainty, and "
              "not-legal-advice label.\n\n" + safe_context(redact(grounded)))
    body = json.dumps({"model": model, "prompt": prompt, "stream": False,
                       "options": {"temperature": 0.0}}).encode()
    request = urllib.request.Request(
        base_url.rstrip("/") + "/api/generate", data=body,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            candidate = json.loads(response.read()).get("response", "")
    except Exception as exc:  # fail closed to deterministic answer
        return RuntimeResult(grounded, False, f"ollama unavailable: {exc}",
                             _audit(text, grounded))
    reasons = validate_model_output(grounded, candidate)
    if reasons:
        return RuntimeResult(grounded, False,
                             "model output rejected: " + "; ".join(reasons),
                             _audit(text, grounded, candidate))
    return RuntimeResult(candidate, True, "", _audit(text, grounded, candidate))


def build_langgraph():  # pragma: no cover - optional dependency
    """LangGraph flow with structural human interrupt before any send.

    Nodes: emergency_gate -> compose -> policy_check -> human_review.
    There is deliberately no send node in this repo: a steward adds a
    scoped, one-time sender only after gate evidence (see
    agent/evals + SUCCESSOR-ACCEPTANCE-TEST.md).
    """
    try:
        from langgraph.graph import END, StateGraph
        from langgraph.types import interrupt
    except ImportError as exc:
        raise RuntimeError(
            "LangGraph is optional: pip install langgraph on the steward "
            "machine. The deterministic core needs no dependencies.") from exc

    def emergency_gate(state: dict) -> dict:
        emergency = detect_emergency(state.get("text", ""))
        if emergency:
            return {**state, "response": emergency.render(), "stop": True}
        return {**state, "text": redact(state.get("text", "")), "stop": False}

    def compose_node(state: dict) -> dict:
        if state.get("stop"):
            return state
        result = triage(state["text"])
        return {**state, "response": result["response"],
                "hits": [d.path for _, d in result["hits"]]}

    def policy_check(state: dict) -> dict:
        if state.get("stop"):
            return state
        decision = validate_proposal(state.get("response", ""), channel="public")
        return {**state, "policy_allowed": decision.allowed,
                "policy_reasons": decision.reasons}

    def human_review(state: dict) -> dict:
        approved = interrupt({"response": state.get("response", ""),
                              "policy_allowed": state.get("policy_allowed"),
                              "policy_reasons": state.get("policy_reasons", [])})
        return {**state, "approved": bool(approved)}

    graph = StateGraph(dict)
    for name, node in (("emergency_gate", emergency_gate),
                       ("compose", compose_node),
                       ("policy_check", policy_check),
                       ("human_review", human_review)):
        graph.add_node(name, node)
    graph.set_entry_point("emergency_gate")
    graph.add_edge("emergency_gate", "compose")
    graph.add_edge("compose", "policy_check")
    graph.add_edge("policy_check", "human_review")
    graph.add_edge("human_review", END)
    return graph.compile()
