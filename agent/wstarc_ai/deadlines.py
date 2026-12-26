"""Deadline date math. Explicit arithmetic, labelled uncertainty.

Never invent a deadline: parse only what the person supplied, show the
count, and warn that courts/agencies control service, holiday, and
closure rules -- verify on the notice and with the office same day.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y", "%B %d, %Y", "%B %d %Y",
            "%b %d, %Y", "%b %d %Y", "%d %B %Y", "%d %B, %Y", "%Y/%m/%d")
_DATE_RE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|\d{1,2}-\d{1,2}-\d{4}|"
    r"(?:January|February|March|April|May|June|July|August|September|October|"
    r"November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.?\s+"
    r"\d{1,2},?\s+\d{4})\b", re.I)


def parse_date(value: str | date | None) -> date | None:
    if value is None or isinstance(value, date):
        return value
    text = str(value).strip()
    from datetime import datetime
    for fmt in _FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    m = _DATE_RE.search(text)
    if m and m.group(1) != text:
        return parse_date(m.group(1).replace(".", ""))
    return None


def find_dates(text: str) -> list[date]:
    out = []
    for m in _DATE_RE.finditer(text or ""):
        d = parse_date(m.group(1).replace(".", ""))
        if d:
            out.append(d)
    return out


def federal_holidays(year: int) -> set[date]:
    """US federal holidays including observed weekday shifts.

    Fixed-date holidays falling Saturday are observed Friday; Sunday,
    Monday. Adjacent-year shifts are included when the observed closure
    falls in ``year`` (e.g. Jan. 1, 2028 Saturday -> Dec. 31, 2027).
    Actual dates are retained too; weekend dates are already non-business.
    """
    def nth_weekday(month: int, weekday: int, n: int) -> date:
        d = date(year, month, 1)
        offset = (weekday - d.weekday()) % 7
        return d + timedelta(days=offset + 7 * (n - 1))

    def last_weekday(month: int, weekday: int) -> date:
        d = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
        return d - timedelta(days=(d.weekday() - weekday) % 7)

    holidays = {
        nth_weekday(1, 0, 3), nth_weekday(2, 0, 3), last_weekday(5, 0),
        nth_weekday(9, 0, 1), nth_weekday(10, 0, 2),
        nth_weekday(11, 3, 4),
    }
    for holiday_year in (year - 1, year, year + 1):
        for month, day in ((1, 1), (6, 19), (7, 4), (11, 11), (12, 25)):
            actual = date(holiday_year, month, day)
            observed = actual
            if actual.weekday() == 5:
                observed -= timedelta(days=1)
            elif actual.weekday() == 6:
                observed += timedelta(days=1)
            if actual.year == year:
                holidays.add(actual)
            if observed.year == year:
                holidays.add(observed)
    return holidays


def is_business_day(d: date) -> bool:
    return d.weekday() < 5 and d not in federal_holidays(d.year)


def add_business_days(start: date, n: int) -> date:
    """Move n business days from start (start itself not counted)."""
    step = 1 if n >= 0 else -1
    remaining, d = abs(n), start
    while remaining:
        d += timedelta(days=step)
        if is_business_day(d):
            remaining -= 1
    return d


def business_days_between(start: date, end: date) -> int:
    if end < start:
        return -business_days_between(end, start)
    count, d = 0, start
    while d < end:
        d += timedelta(days=1)
        if is_business_day(d):
            count += 1
    return count


@dataclass(frozen=True)
class Deadline:
    deadline: date
    today: date

    @property
    def days_left(self) -> int:
        return (self.deadline - self.today).days

    @property
    def business_days_left(self) -> int:
        return business_days_between(self.today, self.deadline)

    @property
    def urgency(self) -> str:
        if self.days_left <= 3:
            return "red"
        if self.days_left <= 14:
            return "amber"
        return "green"

    @property
    def act_by(self) -> date:
        """Safety-margin action date: 2 business days before deadline."""
        return add_business_days(self.deadline, -2)

    def describe(self) -> str:
        d, left = self.deadline.isoformat(), self.days_left
        if left < 0:
            when = f"{-left} day(s) ago -- it may already be late; call today anyway, late options sometimes exist"
        elif left == 0:
            when = "TODAY"
        elif left == 1:
            when = "tomorrow (1 day)"
        else:
            when = f"in {left} days ({self.business_days_left} business days)"
        note = ""
        if not is_business_day(self.deadline):
            note = (" Note: that date falls on a weekend/holiday -- offices "
                    "may be closed and the controlling rule may shift it; "
                    "verify with the court/agency, do not assume an extension.")
        margin = (" Act today: inside the 2-business-day safety margin." if self.today >= self.act_by and left >= 0 else f" Safety margin: act by {self.act_by.isoformat()} (2 business days before), earlier if service/counting is uncertain.")
        return f"Deadline {d}: {when}. Urgency: {self.urgency.upper()}.{margin}{note}"


def assess(deadline: str | date | None, today: date | None = None) -> Deadline | None:
    d = parse_date(deadline)  # type: ignore[arg-type]
    return Deadline(d, today or date.today()) if d else None
