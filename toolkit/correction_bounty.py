"""Correction bounty with no money.

Reward is credit, points, and public thanks. Accuracy is the currency:
primary source required, claims not people, duplicates earn nothing,
self-corrections earn honesty credit, and the ledger is hash-chained so
quiet edits are visible.
"""
from __future__ import annotations

import hashlib
import json
import re

SEVERITY_POINTS = {"typo": 1, "stale_phone": 5, "wrong_amount": 10,
                   "wrong_deadline": 25, "dangerous": 50}
PRIMARY_HINTS = (".gov", ".edu", "court", "legislature", "agency", "official")


def normalize_claim(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).split()


def claim_fingerprint(file: str, claim: str) -> str:
    words = " ".join(normalize_claim(claim))
    return hashlib.sha256(f"{file}|{words}".encode()).hexdigest()[:16]


def score(submission: dict, existing_fingerprints: set[str]) -> dict:
    """Score one correction submission. Fail closed on weak evidence."""
    reasons = []
    severity = submission.get("severity", "")
    if severity not in SEVERITY_POINTS:
        reasons.append("unknown severity")
    source = str(submission.get("primary_source_url", ""))
    if not source.startswith("https://"):
        reasons.append("primary source https URL required")
    elif not any(h in source.lower() for h in PRIMARY_HINTS):
        reasons.append("source does not look primary; human review required")
    if submission.get("contains_case_details"):
        reasons.append("case details forbidden: claims, never people")
    fp = claim_fingerprint(str(submission.get("file", "")),
                           str(submission.get("claim", "")))
    if fp in existing_fingerprints:
        reasons.append("duplicate claim")
    if reasons:
        return {"accepted": False, "points": 0, "fingerprint": fp, "reasons": reasons}
    points = SEVERITY_POINTS[severity]
    if submission.get("self_correction"):
        points += 2  # honesty bonus: correcting your own error is the culture
    if submission.get("where_spread"):
        points += 3  # finding every copy matters as much as the fix
    return {"accepted": True, "points": points, "fingerprint": fp,
            "reasons": ["primary source supplied; human verifies before merge"],
            "reward": "public credit and thanks; no money, no leaderboard pressure"}


def append_ledger(entries: list[dict], entry: dict) -> list[dict]:
    """Hash-chain ledger entries; tampering breaks the chain visibly."""
    prev = entries[-1]["hash"] if entries else "genesis"
    body = {k: entry[k] for k in sorted(entry) if k != "hash"}
    digest = hashlib.sha256(
        (prev + json.dumps(body, sort_keys=True)).encode()).hexdigest()
    return entries + [{**body, "prev": prev, "hash": digest}]


def verify_ledger(entries: list[dict]) -> bool:
    prev = "genesis"
    for entry in entries:
        if entry.get("prev") != prev:
            return False
        body = {k: entry[k] for k in sorted(entry) if k not in {"hash", "prev"}}
        expect = hashlib.sha256(
            (prev + json.dumps(body, sort_keys=True)).encode()).hexdigest()
        if entry.get("hash") != expect:
            return False
        prev = entry["hash"]
    return True
