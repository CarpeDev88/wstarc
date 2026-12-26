"""Pattern Watch dataset schema: institutions, never individual recipients.

Aim up. Allegation, investigation, charge, settlement, and finding are
different things and stay different in the data. Opportunity to respond
is a field, not a courtesy.
"""
from __future__ import annotations

from datetime import date

STATUSES = {"allegation", "investigation", "charge", "settlement",
            "finding", "dismissed", "corrected"}
TARGETS = {"institution", "agency", "company", "organized_scheme"}
REQUIRED = ("id", "title", "target_type", "status", "jurisdiction",
            "sources", "evidence_level", "first_seen", "opportunity_to_respond")


def validate_record(rec: dict) -> list[str]:
    errs = [f"missing {k}" for k in REQUIRED if k not in rec]
    if errs:
        return errs
    if rec["target_type"] not in TARGETS:
        errs.append("target must be institution/agency/company/organized scheme")
    if rec["status"] not in STATUSES:
        errs.append("bad status")
    if rec.get("individual_recipient"):
        errs.append("individual benefit recipients are never Pattern Watch targets")
    sources = rec["sources"]
    if not isinstance(sources, list) or not sources:
        errs.append("at least one source required")
    else:
        for src in sources:
            if not str(src.get("url", "")).startswith("https://"):
                errs.append("source url must be https")
            if src.get("independence_group") is None:
                errs.append("each source needs independence_group")
    if not isinstance(rec["evidence_level"], int) or not 0 <= rec["evidence_level"] <= 4:
        errs.append("evidence_level 0-4")
    try:
        date.fromisoformat(rec["first_seen"])
    except (ValueError, TypeError):
        errs.append("first_seen must be YYYY-MM-DD")
    if rec["opportunity_to_respond"] not in {"offered", "responded", "declined",
                                             "not_yet", "not_applicable_authority_finding"}:
        errs.append("bad opportunity_to_respond")
    return errs


def publishable(rec: dict) -> dict:
    """Threshold: authority material, or 3 independent groups at level 2+,
    or severe hard evidence with corroboration. Below: log, help, name nothing."""
    errs = validate_record(rec)
    if errs:
        return {"publishable": False, "reasons": errs}
    groups = {s["independence_group"] for s in rec["sources"]}
    authority = any(s.get("authority_published") for s in rec["sources"])
    level = rec["evidence_level"]
    ok = authority or (len(groups) >= 3 and level >= 2) or (level >= 4 and len(groups) >= 2)
    reasons = []
    if not ok:
        reasons.append("below threshold: log and help individuals, name nothing public")
    if rec["status"] == "allegation" and rec["opportunity_to_respond"] == "not_yet":
        ok = False
        reasons.append("offer opportunity to respond before naming an allegation")
    return {"publishable": ok, "independent_groups": len(groups),
            "authority_published": authority, "reasons": reasons}
