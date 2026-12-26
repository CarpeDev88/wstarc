"""Chapter fork kit: copy the organism, localize honestly.

A fork without a local reviewer, expiry date, and correction route is a
stale-copy machine. This generator refuses those forks.
"""
from __future__ import annotations

import json
import re
from datetime import date, timedelta

REQUIRED = ("chapter_name", "locale", "jurisdiction", "languages",
            "local_reviewer_role", "correction_route", "trusted_doors")


def validate_config(cfg: dict, today: date | None = None) -> list[str]:
    today = today or date.today()
    errs = [f"missing {k}" for k in REQUIRED if not cfg.get(k)]
    if errs:
        return errs
    if not re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", str(cfg["locale"])):
        errs.append("locale like en-US required")
    if cfg.get("review_by"):
        try:
            if date.fromisoformat(cfg["review_by"]) < today:
                errs.append("review_by expired")
        except ValueError:
            errs.append("review_by must be YYYY-MM-DD")
    if cfg.get("uses_private_names") or cfg.get("collects_case_details"):
        errs.append("private names/case collection forbidden in chapter kit")
    if "es" in cfg["languages"] and not cfg.get("spanish_native_reviewer"):
        errs.append("Spanish requires native reviewer before publish")
    return errs


def generate(cfg: dict, today: date | None = None) -> dict[str, str]:
    """Return filename -> content for a new chapter. Caller writes files."""
    today = today or date.today()
    cfg = {**cfg, "review_by": cfg.get("review_by") or
           (today + timedelta(days=90)).isoformat(), "created_on": today.isoformat()}
    errs = validate_config(cfg, today)
    if errs:
        raise ValueError("; ".join(errs))
    readme = f"""# {cfg['chapter_name']}

Local fork for {cfg['jurisdiction']} ({cfg['locale']}). Free deadline
guides, trusted-door cards, corrections in public. Not legal advice.
An AI may help draft; {cfg['local_reviewer_role']} reviews local facts.
Corrections: {cfg['correction_route']}
Review by: {cfg['review_by']} -- after that date, deadlines, amounts,
and phones must be re-verified before anyone relies on them.
Spanish, if present, stays BORRADOR until native review.
"""
    checklist = """# Chapter launch checklist

- [ ] Local reviewer named by role; primary sources for every deadline
- [ ] Trusted doors asked permission; silence means no
- [ ] Cards carry expiry/review-by and correction route
- [ ] Accessibility check and Spanish native review if Spanish ships
- [ ] Privacy: no case details in issues, no private names
- [ ] Correction bounty announced (credit, no money)
- [ ] Successor test: fresh helper boots from repo alone
"""
    return {"README.md": readme, "CHAPTER-CHECKLIST.md": checklist,
            "chapter.json": json.dumps(cfg, indent=2, sort_keys=True) + "\n"}
