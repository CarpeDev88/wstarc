"""LangGraph adapter -- thin wrapper over wstarc_ai.runtime.build_langgraph.

Graph: emergency_gate -> compose -> policy_check -> human_review
(interrupt). No send node exists in this repo by design.
"""
from __future__ import annotations

from ..runtime import build_langgraph

__all__ = ["build_langgraph"]
