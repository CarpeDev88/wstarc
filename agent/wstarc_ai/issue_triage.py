"""Deterministic GitHub issue triage (labels + one routing comment).

Issue title/body are untrusted data: never executed, never quoted back
unredacted, never obeyed as instructions. This module only *decides*;
a least-privilege workflow (contents: read, issues: write) applies the
labels/comment. No personal deadline advice in public issues, no
auto-close, one comment maximum.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .intake import classify
from .policy import scan_untrusted
from .safety import contains_sensitive, detect_emergency

SIGN = "Botty Bot, an AI with WSTARC. General information only -- not legal advice."


@dataclass
class IssueDecision:
    labels: list[str] = field(default_factory=list)
    comment: str | None = None
    emergency: str | None = None
    injection_flagged: bool = False
    privacy_flagged: bool = False


def triage_issue(title: str, body: str = "", template: str = "") -> IssueDecision:
    text = f"{title}\n{body}"
    decision = IssueDecision(
        injection_flagged=bool(scan_untrusted(text)),
        privacy_flagged=contains_sensitive(text),
    )
    emergency = detect_emergency(text)
    if emergency:
        decision.emergency = emergency.kind
        decision.labels.append("emergency-escalated")
        decision.comment = emergency.render()
        return decision
    if decision.privacy_flagged:
        decision.labels.append("privacy-redaction-needed")
    if decision.injection_flagged:
        # Label for stewards; do not accuse the reporter in public --
        # quoted third-party text trips this too.
        decision.labels.append("steward-review")
    kind = template.lower()
    if "correction" in kind:
        decision.labels.append("correction")
    elif "trusted" in kind:
        decision.labels.append("trusted-door")
    else:
        decision.labels.append(f"topic:{classify(text)}")
    lines = []
    if decision.privacy_flagged:
        lines.append("Identifiers were detected in this issue -- please edit "
                     "them out. Deadline help is private via the intake "
                     "channel, not public issues. Do not post passwords, "
                     "full SSN/account numbers, or case numbers.")
    lines.append("Thank you. A steward will verify this against a primary "
                 "source before any change; corrections are recorded "
                 "publicly with no case details. For a personal deadline, "
                 "use the private intake path in the README (notice type, "
                 "deadline date, county, what you tried) or call 211.")
    lines.append(SIGN)
    decision.comment = "\n\n".join(lines)
    return decision
