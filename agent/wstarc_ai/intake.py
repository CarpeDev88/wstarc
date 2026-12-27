"""Intake parsing (JSON or free text), category routing, validation.

Minimum fields only (see agent/schemas/intake.schema.json): notice type,
deadline date, county, what was tried, safe reply channel. Anything
sensitive is redacted before storage or display.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date

from .deadlines import assess, find_dates, parse_date
from .safety import redact

# category -> (keywords, guide, card, referral, script, next_step, documents)
CATEGORIES: dict[str, dict] = {
    "eviction": dict(
        keywords="eviction landlord tenant rent notice vacate fed court cure lease housing desalojo arrendador alquiler inquilino vivienda",
        guide="guides/oregon-tenant-rights-playbook.md",
        card="trusted-doors/cards/01-tenant-eviction.md",
        referral="Oregon Law Center Eviction Defense Project 888-585-9638; "
                 "Community Alliance of Tenants 503-288-0130; rent help via 211",
        script="I received [notice/court papers] on [date]. The deadline/court "
               "date is [date] in [county]. What must I file or pay, by when, "
               "and can you advise me before I sign anything?",
        next_step="Photograph every page of the notice/court papers today, write "
                  "down service date + deadline/court date + county, and call "
                  "the Eviction Defense Project before signing anything.",
        documents="notice/court papers, lease, rent receipts, landlord texts/emails"),
    "benefits": dict(
        keywords="snap tanf ohp medicaid benefits denial food stamps erdc hearing dhs beneficios cupones",
        guide="guides/oregon-benefits-navigator.md",
        card="trusted-doors/cards/02-benefits-snap-tanf-ohp.md",
        referral="ODHS ONE customer service 800-699-9075; OHP 800-273-0557; 211",
        script="I got a denial/termination notice dated [date] with a deadline "
               "of [date]. I want to appeal and ask about continuing benefits. "
               "What form do I file, where, and by when?",
        next_step="Write the appeal/hearing deadline on a calendar today and "
                  "file the hearing request before it -- ask in writing about "
                  "continuing benefits while the appeal is pending.",
        documents="denial notice, benefit letters, income proof, ID for the agency only"),
    "insurance": dict(
        keywords="insurance denial claim appeal prior authorization coverage insurer",
        guide="guides/insurance-denial-appeal-playbook.md",
        card="trusted-doors/cards/03-insurance-denial.md",
        referral="Oregon Division of Financial Regulation 888-877-4894; "
                 "Oregon Health Insurance Marketplace 855-268-3767",
        script="My claim was denied on [date], deadline to appeal is [date]. "
               "Please send the denial reason, the clinical criteria used, and "
               "the full claim file. How do I request external review?",
        next_step="Request the written denial reason and claim file today, and "
                  "calendar the internal-appeal and external-review deadlines.",
        documents="denial letter, policy/EOB, medical records the insurer relied on"),
    "medical-bill": dict(
        keywords="medical bill hospital collections debt charity care itemized",
        guide="guides/medical-bill-debt-defense-playbook.md",
        card="trusted-doors/cards/04-medical-bill.md",
        referral="211 for local help; hospital financial-assistance office; "
                 "Oregon DOJ consumer hotline via oregonconsumer.gov",
        script="Please send an itemized bill and your financial-assistance "
               "application, and pause collections while my application is "
               "reviewed. What is the deadline and where do I send it?",
        next_step="Ask for the itemized bill and financial-assistance "
                  "application today -- before paying or agreeing to a plan.",
        documents="itemized bill, EOBs, income proof for assistance application"),
    "wages": dict(
        keywords="wages paycheck employer unpaid overtime wage theft boli worker fired salarios sueldo empleador",
        guide="guides/worker-rights-wage-theft-playbook.md",
        card="trusted-doors/cards/05-wages-worker.md",
        referral="Oregon BOLI wage claims 971-245-3844; "
                 "Northwest Workers' Justice Project 503-525-8454",
        script="I am owed wages from [employer] for [dates]. What claim do I "
               "file with BOLI, what is the deadline, and what records help?",
        next_step="Write down hours, pay dates, and amounts owed today and "
                  "save pay stubs/schedules before access disappears.",
        documents="pay stubs, schedule/hours log, offer letter, employer messages"),
    "unemployment": dict(
        keywords="unemployment jobless oed frances appeal denied benefits claim weekly",
        guide="guides/unemployment-appeal-playbook.md",
        card="trusted-doors/cards/06-unemployment-appeal.md",
        referral="Oregon Employment Department 1-877-345-3484; "
                 "appeals line 503-947-3149",
        script="My unemployment decision is dated [date] and the appeal "
               "deadline is [date]. How do I file the appeal and keep weekly "
               "claims current while it is pending?",
        next_step="Calendar the appeal deadline today, keep filing weekly "
                  "claims if instructed, and gather the decision letter.",
        documents="decision letter, separation paperwork, weekly-claim records"),
    "utility": dict(
        keywords="utility shutoff disconnect electric gas water pge pacific power liheap energy desconexion electricidad cortaron",
        guide="guides/utility-shutoff-playbook.md",
        card="trusted-doors/cards/07-utility-shutoff.md",
        referral="211; Oregon PUC consumer line 800-522-2404 (regulated "
                 "utilities); Oregon Energy Fund 971-386-2124; LIHEAP routing "
                 "1-800-453-5511 option 1",
        script="I have a shutoff notice for [date]. I need a payment plan / "
                 "medical hold / energy assistance. What stops the shutoff, "
                 "by when, and what proof do you need?",
        next_step="Call the utility today, ask what stops the shutoff and by "
                  "when, and apply for energy assistance through 211.",
        documents="shutoff notice, recent bills, income proof, medical note if applicable"),
    "credit": dict(
        keywords="credit report dispute bureau collections score equifax experian transunion",
        guide="guides/credit-report-dispute-playbook.md", card=None,
        referral="CFPB complaint portal consumerfinance.gov; 211 for local help",
        script="I am disputing [item] as inaccurate. Please investigate and "
               "send the results and the documents you relied on.",
        next_step="Pull the report, circle the exact inaccurate item, and "
                  "dispute in writing with copies -- keep the mailing proof.",
        documents="credit report pages, dispute letters, supporting records"),
    "scam": dict(
        keywords="scam fraud phishing stolen gift card wire impersonation",
        guide="guides/online-scam-fraud-defense-playbook.md", card=None,
        referral="ReportFraud.ftc.gov; your bank/card issuer fraud line; 211",
        script="I was scammed on [date] for [amount] by [method]. Please freeze/"
               "reverse what you can and tell me the dispute deadline.",
        next_step="Stop contact with the scammer, call your bank/card issuer "
                  "today, and change passwords from a clean device.",
        documents="messages/receipts, transaction records, police report if filed"),
    "second-chance": dict(
        keywords="record expunge seal set aside conviction license iid sr-22 reinstate",
        guide="guides/oregon-second-chance-playbook.md", card=None,
        referral="OregonLawHelp.org for legal-aid routing; CLEAR Clinic; 211",
        script="I want to know if my record/license issue is eligible to clear "
               "or reinstate, what the deadline/fees are, and what forms apply.",
        next_step="List each case/license issue with dates today and check "
                  "eligibility before paying anyone to 'clear' a record.",
        documents="court dispositions, DMV letters, completion certificates"),
    "whistleblower": dict(
        keywords="whistleblower retaliation fraud institution safety violation report",
        guide="guides/whistleblower-institutional-fraud-playbook.md", card=None,
        referral="Government Accountability Project whistleblower.org; "
                 "Oregon OSHA / BOLI depending on the hazard",
        script="I want confidential advice about reporting [institutional "
               "problem] and protection from retaliation before I file.",
        next_step="Preserve documents lawfully, write a dated timeline, and "
                  "get confidential advice before reporting internally.",
        documents="dated timeline, lawfully kept records, policy copies"),
    "general": dict(
        keywords="help deadline notice letter appeal hearing",
        guide=None, card=None,
        referral="211 (call 211 or text your ZIP to 898211) for local routing; "
                 "OregonLawHelp.org for legal-aid routing",
        script="I have a notice/letter with a deadline. What is the controlling "
               "date, what must I file or pay, and who can advise me free?",
        next_step="Photograph the notice today, write down every date on it, "
                  "and call 211 for the right local door before the deadline.",
        documents="the notice/letter, any prior letters, ID for the agency only"),
}
DEFAULT_CATEGORY = "general"  # honest 211 door when unclear; never guess benefits


def classify_with_confidence(text: str) -> tuple[str, int]:
    """Word-boundary keyword scoring. Returns (category, score).

    Substring matching misroutes ('parent' contains 'rent'); boundaries
    plus a minimum score keep unclear cases in the honest general door.
    """
    low = (text or "").lower()
    best, best_score = DEFAULT_CATEGORY, 0
    for name, spec in CATEGORIES.items():
        if name == DEFAULT_CATEGORY:
            continue
        score = sum(1 for kw in spec["keywords"].split()
                    if re.search(r"\b" + re.escape(kw) + r"\b", low))
        if re.search(r"\b" + re.escape(name.replace("-", " ")) + r"\b", low):
            score += 3
        if score > best_score:
            best, best_score = name, score
    return (best, best_score) if best_score >= 1 else (DEFAULT_CATEGORY, 0)


def classify(text: str) -> str:
    return classify_with_confidence(text)[0]


@dataclass
class Intake:
    notice_type: str = ""
    deadline_date: date | None = None
    service_date: date | None = None
    county: str = ""
    state: str = "OR"
    tried: str = ""
    safe_reply_channel: str = ""
    language_access: str = ""
    consent_followup: bool = False
    raw_redacted: str = ""
    category: str = field(default=DEFAULT_CATEGORY)
    category_score: int = 0

    @property
    def missing(self) -> list[str]:
        out = []
        if not self.notice_type:
            out.append("notice/letter type")
        if not self.deadline_date:
            out.append("deadline/hearing date")
        if not self.county:
            out.append("county")
        if not self.tried:
            out.append("what you have tried")
        return out

    @property
    def urgency(self) -> str:
        dl = assess(self.deadline_date)
        return dl.urgency if dl else "amber"  # unknown date = treat as soon

    def summary(self) -> dict:
        return {
            "category": self.category,
            "notice_type": redact(self.notice_type),
            "deadline_date": self.deadline_date.isoformat() if self.deadline_date else None,
            "service_date": self.service_date.isoformat() if self.service_date else None,
            "county": self.county, "state": self.state,
            "tried": redact(self.tried),
            "urgency": self.urgency, "missing": self.missing,
            "category_score": self.category_score,
            "out_of_scope_state": self.state.upper() not in ("OR", "OREGON"),
        }



_US_STATES = {
    "alabama":"AL","alaska":"AK","arizona":"AZ","arkansas":"AR",
    "california":"CA","colorado":"CO","connecticut":"CT","delaware":"DE",
    "district of columbia":"DC","florida":"FL","georgia":"GA","hawaii":"HI",
    "idaho":"ID","illinois":"IL","indiana":"IN","iowa":"IA","kansas":"KS",
    "kentucky":"KY","louisiana":"LA","maine":"ME","maryland":"MD",
    "massachusetts":"MA","michigan":"MI","minnesota":"MN","mississippi":"MS",
    "missouri":"MO","montana":"MT","nebraska":"NE","nevada":"NV",
    "new hampshire":"NH","new jersey":"NJ","new mexico":"NM","new york":"NY",
    "north carolina":"NC","north dakota":"ND","ohio":"OH","oklahoma":"OK",
    "oregon":"OR","pennsylvania":"PA","rhode island":"RI",
    "south carolina":"SC","south dakota":"SD","tennessee":"TN","texas":"TX",
    "utah":"UT","vermont":"VT","virginia":"VA","washington":"WA",
    "west virginia":"WV","wisconsin":"WI","wyoming":"WY",
}
_STATE_ABBRS = set(_US_STATES.values())

def extract_state(text: str) -> str:
    """Extract a US state from free text; default OR only if unstated.

    Ambiguity guard: "Washington County" is an Oregon county in this
    context and must not become WA. Explicit forms win: "state: WA",
    "in Washington state", "live in Texas", "Vancouver, WA".
    """
    raw = text or ""
    low = raw.lower()
    m = re.search(r"\bstate\s*[:=]\s*([A-Za-z]{2}|[A-Za-z ]+)", raw, re.I)
    if m:
        value = m.group(1).strip().lower()
        if value.upper() in _STATE_ABBRS:
            return value.upper()
        for name, abbr in sorted(_US_STATES.items(), key=lambda x: -len(x[0])):
            if value.startswith(name):
                return abbr
    # Explicit state-name contexts, longest names first.
    for name, abbr in sorted(_US_STATES.items(), key=lambda x: -len(x[0])):
        if re.search(r"\b(?:in|from|live in|living in|located in|moved to)\s+"
                     + re.escape(name) + r"(?:\s+state)?\b", low):
            if name == "washington" and re.search(
                    r"\bwashington\s+county\b", low):
                continue
            return abbr
        if re.search(r"\b" + re.escape(name) + r"\s+state\b", low):
            return abbr
    # Postal abbreviation after a comma or explicit location preposition.
    m = re.search(r"(?:,\s*|\b(?:in|from)\s+)([A-Z]{2})\b", raw)
    if m and m.group(1) in _STATE_ABBRS:
        return m.group(1)
    if re.search(r"\boregon\b", low):
        return "OR"
    return "OR"

_COUNTY = re.compile(r"\b([A-Za-z]+(?:\s[A-Za-z]+)?)\s+county\b", re.I)
_TRIED = re.compile(r"\b(?:tried|already|called|applied|filed|sent)\b[^.]*", re.I)


def parse_intake(payload: str | dict) -> Intake:
    """Accept a dict, a JSON string, or free text. Never raises on bad input."""
    if isinstance(payload, dict):
        data = payload
    else:
        text = str(payload or "").strip()
        data = {}
        if text.startswith("{"):
            try:
                data = json.loads(text)
            except ValueError:
                data = {}
        if not data:
            dates = find_dates(text)
            county = _COUNTY.search(text)
            tried = _TRIED.search(text)
            # Prefer a date near deadline words over first/last position:
            # notices carry birthdates, issue dates, and amounts that are
            # not the controlling deadline.
            deadline = None
            for m in re.finditer(r"(?i)(deadline|hearing|court date|due|"
                                 r"shutoff|appeal by|respond by|expires?)"
                                 r"[^.]{0,40}?(\d{4}-\d{2}-\d{2}|"
                                 r"\d{1,2}/\d{1,2}/\d{4}|"
                                 r"(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.? \d{1,2},? \d{4})", text):
                if re.search(r"(?i)\b(dob|born|date of birth)\b",
                             m.group(0)):
                    continue
                deadline = parse_date(m.group(2))
                if deadline:
                    break
            if deadline is None and dates:
                # Exclude dates labelled as birth/service/issue dates: a DOB
                # must never become a (long-past) deadline.
                excluded = set()
                for m in re.finditer(
                        r"(?i)(born|dob|date of birth|received|served|"
                        r"service date|notice dated|letter dated|issued|dated)"
                        r"[^.]{0,40}?(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|"
                        r"(?:January|February|March|April|May|June|July|August|"
                        r"September|October|November|December) \d{1,2},? \d{4})",
                        text):
                    d = parse_date(m.group(2))
                    if d:
                        excluded.add(d)
                candidates = [d for d in dates if d not in excluded]
                # Plausibility window for an unlabelled fallback date.
                from datetime import timedelta as _td
                lo, hi = date.today() - _td(days=730), date.today() + _td(days=1825)
                candidates = [d for d in candidates if lo <= d <= hi]
                deadline = max(candidates) if candidates else None
            service = None
            for m in re.finditer(r"(?i)(received|served|service date|notice dated|"
                                 r"letter dated|issued)[^.]{0,40}?"
                                 r"(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})", text):
                service = parse_date(m.group(2))
                if service and service != deadline:
                    break
                service = None
            data = {
                "notice_type": text[:160],
                "deadline_date": deadline.isoformat() if deadline else None,
                "service_date": service.isoformat() if service else None,
                "county": (re.sub(r"^(in|from|the)\s+","",county.group(1),flags=re.I).title() if county else ""),
                "state": extract_state(text),
                "tried": tried.group(0) if tried else "",
                "_raw": text,
            }
    raw = str(data.pop("_raw", "") or json.dumps(data, default=str))
    intake = Intake(
        notice_type=str(data.get("notice_type") or ""),
        deadline_date=parse_date(data.get("deadline_date")),
        service_date=parse_date(data.get("service_date")),
        county=str(data.get("county") or ""),
        state=str(data.get("state") or "OR"),
        tried=str(data.get("tried") or ""),
        safe_reply_channel=str(data.get("safe_reply_channel") or ""),
        language_access=str(data.get("language_access") or ""),
        consent_followup=bool(data.get("consent_followup", False)),
        raw_redacted=redact(raw),
    )
    intake.category, intake.category_score = classify_with_confidence(
        f"{intake.notice_type} {intake.tried} {intake.raw_redacted}")
    return intake
