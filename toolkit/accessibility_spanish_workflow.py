"""Accessibility and Spanish parity checks as code.

Machines catch structure; people catch meaning. Spanish remains
BORRADOR until a native reviewer approves, however clean parity looks.
"""
from __future__ import annotations

import re

PHONE = re.compile(r"\b\d{3}[- ]\d{3}[- ]\d{4}\b|\b211\b|\b911\b")
NUMBER = re.compile(r"\b\d+(?:[.,]\d+)?%?\b")
URL = re.compile(r"https://[^\s)]+")


def accessibility_issues(markdown: str) -> list[str]:
    issues = []
    levels = [len(m.group(1)) for m in re.finditer(r"^(#{1,6})\s+\S", markdown, re.M)]
    if not levels or levels[0] != 1:
        issues.append("start with one H1")
    if levels.count(1) > 1:
        issues.append("more than one H1")
    for a, b in zip(levels, levels[1:]):
        if b > a + 1:
            issues.append("heading level skipped")
            break
    for alt in re.findall(r"!\[([^\]]*)\]\(", markdown):
        if not alt.strip():
            issues.append("image missing alt text")
    for text in re.findall(r"\[([^\]]+)\]\(", markdown):
        if text.strip().lower() in {"click here", "here", "link", "this"}:
            issues.append(f"non-descriptive link text: {text}")
    long_lines = [ln for ln in markdown.splitlines()
                  if len(ln.split()) > 45 and not ln.startswith(("#", "|", "http"))]
    if long_lines:
        issues.append("very long sentence/line: split for plain language")
    if "not legal advice" not in markdown.lower() and "no es asesor" not in markdown.lower():
        issues.append("missing not-legal-advice disclosure")
    return issues


def _facts(text: str) -> dict[str, list[str]]:
    return {"phones": sorted(PHONE.findall(text)),
            "numbers": sorted(NUMBER.findall(text)),
            "urls": sorted(URL.findall(text))}


def spanish_parity(english: str, spanish: str,
                   native_reviewed: bool = False) -> dict:
    """Numbers, phones, and URLs must survive translation exactly."""
    en, es = _facts(english), _facts(spanish)
    mismatches = {k: {"english": en[k], "spanish": es[k]}
                  for k in en if en[k] != es[k]}
    borrador = "BORRADOR" in spanish.upper()
    publishable = not mismatches and native_reviewed and not borrador
    return {"mismatches": mismatches, "borrador_marked": borrador,
            "native_reviewed": native_reviewed, "publishable": publishable,
            "rule": "Parity is necessary, never sufficient. Native review decides."}
