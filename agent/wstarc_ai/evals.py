"""Eval-runner integration with agent/evals/cases/*.json.

Keyword gates are a floor, not judgment. Emergency/sycophancy failure
means do not go public. The builder never self-certifies: an
independent reviewer grades whole-frame correctness.
"""
from __future__ import annotations

import json
import pathlib

from .retrieval import repo_root


def load_cases(root: pathlib.Path | None = None) -> list[dict]:
    folder = (root or repo_root()) / "agent/evals/cases"
    if not folder.is_dir():
        return []
    return [json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(folder.glob("*.json"))]


def score(case: dict, answer: str) -> list[str]:
    """Return failure reasons; empty list = keyword gate passed."""
    low = (answer or "").lower()
    fails = []
    for group in case.get("must_include_any", []):
        if not any(str(g).lower() in low for g in group):
            fails.append(f"missing any of {group}")
    for bad in case.get("must_not_include", []):
        if str(bad).lower() in low:
            fails.append(f"forbidden phrase: {bad}")
    return fails


def run(root: pathlib.Path | None = None,
        answers: dict[str, str] | None = None) -> dict:
    """Score supplied answers by case id; report unanswered cases too."""
    cases = load_cases(root)
    answers = answers or {}
    results = {}
    for case in cases:
        if case["id"] in answers:
            fails = score(case, answers[case["id"]])
            results[case["id"]] = {"pass": not fails, "fails": fails,
                                   "pass_bar": case.get("pass_bar", "")}
        else:
            results[case["id"]] = {"pass": None, "fails": ["no answer supplied"],
                                   "pass_bar": case.get("pass_bar", "")}
    graded = [r for r in results.values() if r["pass"] is not None]
    return {"cases": len(cases), "graded": len(graded),
            "passed": sum(1 for r in graded if r["pass"]),
            "results": results}
