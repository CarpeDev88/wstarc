"""Provenance/expiry check against the repo manifest (provenance.json).

Expired guidance is labelled and must be re-verified against primary
sources before anyone relies on its deadlines, amounts, or phones.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
from dataclasses import dataclass
from datetime import date

from .deadlines import parse_date


@dataclass(frozen=True)
class Provenance:
    path: str
    version: str = ""
    verified: str = ""
    review_by: str = ""
    sha256: str = ""

    def expired(self, today: date | None = None) -> bool:
        review = parse_date(self.review_by)
        return bool(review and (today or date.today()) > review)

    def label(self, today: date | None = None) -> str:
        if not self.review_by:
            return "provenance: no manifest entry -- treat as unverified"
        state = "EXPIRED, re-verify before relying" if self.expired(today) \
            else "current"
        return (f"provenance: v{self.version or '?'} verified "
                f"{self.verified or '?'} review-by {self.review_by} ({state})")


def load_provenance(root: pathlib.Path) -> dict[str, Provenance]:
    manifest = root / "provenance.json"
    if not manifest.is_file():
        return {}
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}
    out = {}
    for entry in data.get("entries", []):
        path = entry.get("path", "")
        if path:
            out[path] = Provenance(path, entry.get("version", ""),
                                   entry.get("verified", ""),
                                   entry.get("review_by", ""),
                                   entry.get("sha256", ""))
    return out


def check(root: pathlib.Path, today: date | None = None,
          verify_hashes: bool = False) -> dict:
    """Return {entries, expired[], hash_drift[], missing[]} for the repo."""
    prov = load_provenance(root)
    expired, drift, missing = [], [], []
    for path, entry in sorted(prov.items()):
        if entry.expired(today):
            expired.append(path)
        target = root / path
        if not target.is_file():
            missing.append(path)
        elif verify_hashes and entry.sha256:
            # Canonical hash (matches scripts/provenance.py): the
            # provenance block itself is excluded from the body hash.
            text = target.read_text(encoding="utf-8", errors="replace")
            clean = re.sub(
                r"\n?<!-- wstarc-provenance:start -->.*?"
                r"<!-- wstarc-provenance:end -->\n", "\n", text, flags=re.S)
            digest = hashlib.sha256(clean.encode()).hexdigest()
            if digest != entry.sha256:
                drift.append(path)
    return {"entries": len(prov), "expired": expired,
            "hash_drift": drift, "missing": missing,
            "ok": not (expired or drift or missing)}
