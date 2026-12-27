"""Response composer: one next step, one script, one human referral.

Structure follows agent/TRIAGE-WORKFLOW.md. Emergency input short-
circuits everything. Expired provenance is disclosed, never hidden.
"""
from __future__ import annotations

import pathlib
from datetime import date

from .deadlines import assess
from .intake import CATEGORIES, Intake, parse_intake
from .retrieval import Index, repo_root
from .safety import detect_emergency, redact

DISCLAIMER = ("Botty Bot is an AI with WSTARC. General information only -- "
              "not legal, medical, tax, or benefits advice. No outcome or "
              "money is promised. Emergency: 911. Crisis: call/text 988.")


def triage(payload: str | dict, root: pathlib.Path | None = None,
           today: date | None = None) -> dict:
    """Full pipeline: emergency gate -> intake -> retrieval -> compose."""
    raw_text = payload if isinstance(payload, str) else str(payload)
    emergency = detect_emergency(raw_text)
    if emergency:
        return {"emergency": emergency.kind, "urgency": "red",
                "response": emergency.render(), "hits": []}

    intake = parse_intake(payload)
    # User-derived fields are echoed in the reply: strip markup/control
    # characters and cap length so a crafted county/state cannot inject
    # HTML/markdown into downstream renderers.
    import re as _re
    intake.county = _re.sub(r"[^A-Za-z .'-]", "", redact(intake.county))[:40].strip()
    _state = _re.sub(r"[^A-Za-z ]", "", intake.state or "").strip()
    intake.state = _state[:20] if _state else "OR"
    spec = CATEGORIES[intake.category]
    index = Index(root or repo_root())
    query = f"{intake.category} {intake.notice_type} {intake.tried}"
    hits = index.search(query, top=3)
    if intake.category == "general" and intake.category_score == 0:
        # Unclassified input: BM25 still returns cousins (query contains
        # 'general'). Presenting them as closest guidance misroutes;
        # the honest 211 door stands alone.
        hits = []
    # Guarantee the category guide/card lead even if BM25 ranks a cousin first.
    by_path = {d.path: d for d in index.docs}
    ordered: list = []
    for path in (spec.get("card"), spec.get("guide")):
        if path and path in by_path:
            ordered.append((None, by_path[path]))
    for score, doc in hits:
        if doc.path not in {d.path for _, d in ordered}:
            ordered.append((score, doc))
    referral_docs = [by_path[path] for path in
                     (spec.get("card"), spec.get("guide"))
                     if path and path in by_path]
    referral_provenance = [doc.provenance for doc in referral_docs]
    return {"emergency": None, "intake": intake,
            "hits": ordered[:3],
            "response": compose(intake, ordered[:3], today=today,
                                referral_provenance=referral_provenance)}


def _referral_provenance_line(provenance: list | None,
                              today: date | None = None) -> str:
    """Referral phones inherit expiry from their card/guide source.

    A current-looking HUMAN DOOR line must not outlive the provenance of
    the document its phones came from. Missing provenance is unverified,
    never silently current.
    """
    entries = [p for p in (provenance or []) if p is not None]
    if not entries:
        return ("REFERRAL PROVENANCE: no manifest entry for the referral "
                "source -- treat phones/hours as unverified and confirm "
                "through 211 or the agency's official site before relying.")
    labels = "; ".join(p.label(today) for p in entries)
    if any(p.expired(today) for p in entries):
        return ("REFERRAL PROVENANCE WARNING: referral source is EXPIRED "
                f"({labels}). Verify every phone/hour through 211 or the "
                "agency's official site before relying on it.")
    return f"REFERRAL PROVENANCE: {labels}."


def compose(intake: Intake, hits: list, today: date | None = None,
            referral_provenance: list | None = None) -> str:
    spec = CATEGORIES[intake.category]
    deadline = assess(intake.deadline_date, today=today)
    lines = [
        "I am sorry you are facing this. Here is one clear next step.",
        "",
        f"What this looks like: {intake.category} deadline"
        + (f" in {redact(intake.county)} County, {intake.state}"
           if intake.county else "")
        + ".",
    ]
    if deadline:
        lines.append(deadline.describe())
    else:
        lines.append("Deadline date unknown -- treat it as soon. Photograph "
                     "the notice and write down every date on it today.")
    if intake.state.upper() not in ("OR", "OREGON"):
        lines.append("WARNING: WSTARC guidance is Oregon-specific and may "
                     "not apply in " + redact(intake.state) + ". Call 211 "
                     "in your state for the local door; deadlines differ.")
    if intake.missing:
        lines.append("Still needed to help precisely: "
                     + ", ".join(intake.missing) + ".")
    lines += [
        "",
        f"DO THIS TODAY: {spec['next_step']}",
        "",
        f"SAY THIS: \"{spec['script']}\"",
        "",
        f"HUMAN DOOR: {spec['referral']}. Ask for a free interpreter if "
        "you need one; 211 help is available in English and Spanish.",
        _referral_provenance_line(referral_provenance, today),
        "",
        f"GATHER: {spec['documents']}.",
        "",
        "DO NOT: ignore court/agency papers, pay anyone who demands gift "
        "cards or wire transfers to 'unlock' help, send passwords/full SSN/"
        "full account numbers, or sign an agreement you do not understand "
        "before getting advice if you can avoid it.",
    ]
    if hits:
        if any(doc.provenance and doc.provenance.expired(today)
               for _, doc in hits):
            lines += ["", "EXPIRED GUIDANCE WARNING: at least one source "
                      "below is past its review date. Verify deadlines, "
                      "amounts, and phones with the court/agency or 211 "
                      "before relying on them."]
        lines += ["", "READ (closest published WSTARC guidance):"]
        for score, doc in hits:
            prov = doc.provenance.label(today) if doc.provenance else \
                "provenance: no manifest entry -- treat as unverified"
            lines.append(f"- {doc.title} ({doc.path}) -- {prov}")
    lines += [
        "",
        "UNCERTAINTY: service date, holiday/closure rules, and local "
        "practice can move a deadline. Verify the controlling date on the "
        "notice itself and with the court/agency today; do not rely on "
        "this summary alone.",
        "",
        "REPLY with: notice type, deadline date, county, what you tried. "
        "One follow-up maximum, only with your consent.",
        "",
        DISCLAIMER,
    ]
    # Do NOT redact the composed template: referral phones are public
    # trusted-door numbers. User-derived fields are redacted at intake.
    return "\n".join(lines)
