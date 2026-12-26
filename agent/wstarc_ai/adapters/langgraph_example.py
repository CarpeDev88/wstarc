"""LangGraph sketch -- import-guarded documentation, not a dependency.

Graph: emergency_gate -> intake -> retrieve -> compose -> human_review.
Checkpoints/human interrupts are structural: nothing is sent to a person
without the human_review node approving, until a steward deliberately
changes that policy and records why in CORRECTIONS.md / CHANGELOG.md.
State stores redacted intake fields only.
"""
from __future__ import annotations

from ..compose import triage
from ..safety import detect_emergency, redact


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


def human_review(state: dict) -> dict:
    """Placeholder interrupt: a steward approves/edits before any send."""
    return {**state, "approved": False,
            "note": "awaiting human review; do not send automatically"}


def build_graph():  # pragma: no cover - requires optional dependency
    try:
        from langgraph.graph import END, StateGraph
    except ImportError as exc:
        raise RuntimeError(
            "LangGraph is optional: pip install langgraph on the steward "
            "machine. The core package needs no dependencies.") from exc
    graph = StateGraph(dict)
    graph.add_node("emergency_gate", emergency_gate)
    graph.add_node("compose", compose_node)
    graph.add_node("human_review", human_review)
    graph.set_entry_point("emergency_gate")
    graph.add_edge("emergency_gate", "compose")
    graph.add_edge("compose", "human_review")
    graph.add_edge("human_review", END)
    return graph.compile()
