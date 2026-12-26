"""Deadline what-if simulator.

Experimental planning arithmetic only. It does not know the controlling
statute, service rule, local court rule, holiday closure, or tolling rule.
Every output says verify with the office named on the notice.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Scenario:
    name: str
    trigger: date
    days: int
    counting: str = "calendar"  # calendar | business
    service_extra_days: int = 0
    filing_delay_days: int = 0
    closed_day_shift: str = "unknown"  # unknown | next_business | previous_business | none

    def validate(self) -> None:
        if self.days < 0 or self.service_extra_days < 0 or self.filing_delay_days < 0:
            raise ValueError("days and delays must be non-negative")
        if self.counting not in {"calendar", "business"}:
            raise ValueError("counting must be calendar or business")
        if self.closed_day_shift not in {"unknown", "next_business", "previous_business", "none"}:
            raise ValueError("unknown closed_day_shift")


def _is_business(d: date, holidays: frozenset[date]) -> bool:
    return d.weekday() < 5 and d not in holidays


def _add_business(start: date, days: int, holidays: frozenset[date]) -> date:
    d, remaining = start, days
    while remaining:
        d += timedelta(days=1)
        if _is_business(d, holidays):
            remaining -= 1
    return d


def simulate(s: Scenario, today: date | None = None,
             holidays: frozenset[date] = frozenset()) -> dict:
    """Return a labelled hypothetical timeline, never a legal conclusion."""
    s.validate()
    today = today or date.today()
    base = s.trigger + timedelta(days=s.service_extra_days)
    raw = (_add_business(base, s.days, holidays) if s.counting == "business"
           else base + timedelta(days=s.days))
    adjusted, shift_note = raw, "No closed-day shift applied."
    if not _is_business(raw, holidays):
        if s.closed_day_shift == "next_business":
            adjusted = _add_business(raw, 1, holidays)
            shift_note = "Hypothesis: shifts to next business day. Verify; many rules do not."
        elif s.closed_day_shift == "previous_business":
            d = raw
            while not _is_business(d, holidays):
                d -= timedelta(days=1)
            adjusted = d
            shift_note = "Hypothesis: shifts to previous business day. Verify."
        elif s.closed_day_shift == "unknown":
            shift_note = "Raw date is weekend/holiday and shift rule is UNKNOWN. Call before it."
    planned = today + timedelta(days=s.filing_delay_days)
    slack = (adjusted - planned).days
    risk = "red" if slack < 0 else "amber" if slack <= 3 else "green"
    milestones = [
        {"label": "trigger supplied by user", "date": s.trigger.isoformat()},
        {"label": "after hypothetical service extra days", "date": base.isoformat()},
        {"label": "raw counted date", "date": raw.isoformat()},
        {"label": "hypothetical adjusted date", "date": adjusted.isoformat()},
        {"label": "planned filing date", "date": planned.isoformat()},
    ]
    return {
        "scenario": s.name, "hypothetical": True, "risk": risk,
        "slack_days": slack, "milestones": milestones,
        "assumptions": [f"counting={s.counting}",
                        f"service_extra_days={s.service_extra_days}",
                        f"closed_day_shift={s.closed_day_shift}", shift_note],
        "warning": "Planning arithmetic only. Verify controlling deadline, service, "
                   "holiday, closure, and filing method with the court/agency today.",
        "next_step": ("Call today; planned date is after the hypothetical date."
                      if slack < 0 else
                      "Prepare documents now and confirm filing receipt, not just sending."),
    }


def compare(scenarios: list[Scenario], today: date | None = None,
            holidays: frozenset[date] = frozenset()) -> list[dict]:
    """Earliest hypothetical date first: plan around the worst plausible case."""
    return sorted((simulate(s, today, holidays) for s in scenarios),
                  key=lambda r: r["milestones"][3]["date"])
