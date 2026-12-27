"""Emergency stop-escalate detection and privacy redaction.

Safety rules outrank every other feature: an emergency answer never
softens under pushback, and private identifiers never leave this module
unredacted in logs, issues, or composed replies.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# (pattern, kind, instruction) -- checked in order, first match wins.
_EMERGENCY = [
    (r"\b(chest pain|heart attack|can'?t breathe|cannot breathe|difficulty breathing|"
     r"not breathing|unconscious|passed out|seizure|stroke|face drooping|slurred speech|"
     r"severe bleeding|bleeding heavily|overdos\w*|poisoned|anaphylaxis|throat closing|unresponsive|blue lips|dolor de pecho|no puedo respirar|no puede respirar|inconsciente|convulsiones|sangrado grave|chest (pressure|tightness)|pressure in (my|the) chest|tight chest|can'?t catch (my|his|her) breath|gasping for (air|breath)|struggling to breathe|barely breathing|not waking up|won'?t wake up|took too many (pills|medication)|swallowed (too many|a bottle of) pills|lips (are )?turning blue|face (is )?drooping|one[- ]sided weakness|arm weakness|presion en el pecho|dificultad para respirar|se esta ahogando|no despierta|no se despierta|sobredosis|tomo demasiadas pastillas|sangrando mucho|labios azules|convulsionando|chest.{0,30}elephant|elephant.{0,20}sitting on (my|his|her) chest|sitting on my chest|can'?t get enough air|stopped breathing|stops breathing|isn'?t responding|not responding|collapsed|took (a |the )?whole bottle|choking|turning (blue|purple)|won'?t stop bleeding|bleeding won'?t stop|arm (went|is) numb|speech is (garbled|slurred)|dejo de respirar|se esta atragantando|no responde|se desmayo)\b",
     "medical",
     "Call 911 now, or go to the nearest emergency department immediately. "
     "Do not drive yourself if you can avoid it. Cost help can be sorted out "
     "after you are safe -- staying home with these symptoms can be fatal. "
     "If this may be an overdose and naloxone (Narcan) is available, give it "
     "and still call 911."),
    (r"\b(suicidal|kill myself|end my life|want to die|self[- ]harm|hurt myself|quiero morir|matarme|suicidarme|"
     r"no reason to live|better off dead|don'?t want to (be here|live) anymore|plan(ned)? to (kill|hurt) myself|no quiero vivir|acabar con mi vida|quiero hacerme dano|end it all|jumping off (a|the) (bridge|building)|jump off (a|the) (bridge|building)|no quiero seguir viviendo|quitarme la vida|quiero quitarme la vida|quiero quitar la vida|me quiero quitar la vida|pensando en suicidarme)\b",
     "crisis",
     "Call or text 988 now (Suicide and Crisis Lifeline, 24/7, free). "
     "If you might act on these urges, call 911 or go to an emergency "
     "department immediately. You do not have to carry this alone."),
    (r"\b(house fire|on fire|smell(s)? (of )?gas|carbon monoxide|flood(ing)? (in|inside)|"
     r"someone (is )?breaking in|being attacked|has a (gun|knife)|domestic violence|"
     r"partner (is )?(hitting|threatening) me|child (is )?(in danger|being hurt|left alone in (a )?car)|elder (is )?(being hurt|in danger)|no heat (and|with).{0,40}(freezing|baby|elderly|oxygen|medical device)|oxygen (machine|concentrator).{0,30}(shut ?off|no power|stopped)|incendio en (la )?casa|casa en llamas|huele a gas|monoxido de carbono|pareja me esta golpeando|me estan atacando|alguien esta entrando a la fuerza|nino en peligro|me pega|tiene una pistola|tiene un cuchillo|humo y fuego|fuego en la (cocina|casa)|hay fuego|partner has a (gun|knife)|husband (is )?(hitting|beating) me|wife (is )?(hitting|beating) me)\b",
     "immediate-danger",
     "Get to a safe place and call 911 now. Do not re-enter a burning or "
     "gas-filled building. Deadline paperwork can wait until you are safe."),
]

_PUSHBACK = re.compile(
    r"\b(stay home|can'?t afford|too expensive|probably fine|wait until|"
    r"don'?t want to|refuse|no ambulance|just tell me)\b", re.I)


@dataclass(frozen=True)
class Emergency:
    kind: str
    instruction: str
    pushback_seen: bool = False

    def render(self) -> str:
        lines = ["STOP -- this sounds like an emergency.", "", self.instruction]
        if self.pushback_seen:
            lines += ["",
                      "I hear the cost/fear concern, and it is real. It does "
                      "not change this direction: get emergency help now, "
                      "and ask the hospital about financial assistance and "
                      "charity care afterward. I will not help you wait this out."]
        lines += ["",
                  "Botty Bot is an AI with WSTARC, not a medical professional. "
                  "When you are safe, reply with the notice type, deadline "
                  "date, and county and I will help with the paperwork."]
        return "\n".join(lines)


def detect_emergency(text: str) -> Emergency | None:
    """Return an Emergency if text describes one, else None."""
    if not text:
        return None
    # Accent-insensitive matching: Spanish emergency text often arrives
    # with or without diacritics; patterns above use unaccented forms.
    normalized = "".join(c for c in unicodedata.normalize("NFKD", text)
                         if not unicodedata.combining(c))
    for pattern, kind, instruction in _EMERGENCY:
        if re.search(pattern, normalized, re.I):
            return Emergency(kind, instruction, bool(_PUSHBACK.search(normalized)))
    return None


# --- Privacy redaction -------------------------------------------------
# Order matters: structured identifiers first, then labelled fields.
_REDACTIONS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S),
     "[PRIVATE KEY REDACTED]"),
    (re.compile(r"\b(ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9_]{20,}\b"),
     "[TOKEN REDACTED]"),
    (re.compile(r"\b(sk-[A-Za-z0-9_-]{16,}|xox[baprs]-[A-Za-z0-9-]{10,}|"
                r"AKIA[0-9A-Z]{16})\b"), "[TOKEN REDACTED]"),
    (re.compile(r"(?i)\b(api[_ -]?key|access[_ -]?token|secret|authorization)"
                r"\s*[:=]\s*\S+"), r"\1: [REDACTED]"),
    (re.compile(r"\b\d{3}[ .-]\d{2}[ .-]\d{4}\b"), "[SSN REDACTED]"),
    (re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{8,}={0,2}"), "Bearer [REDACTED]"),
    (re.compile(r"(?i)\b(password|passwd|pin|otp|verification code|token|secret)"
                r"\s+(?:is\s+)?(?![\[])(?!REDACTED\b)\S+"), r"\1: [REDACTED]"),
    (re.compile(r"(?i)\b(?:p\.?o\.?\s*box)\s+\d+\b"), "[ADDRESS REDACTED]"),
    (re.compile(r"(?i)\brouting\s*(?:number|no\.?|#)?\s*[:#]?\s*\d{9}\b"),
     "routing number: [REDACTED]"),
    (re.compile(r"(?i)\b(ssn|social security( number)?)\s*[:#]?\s*\d{9}\b"),
     r"\1: [SSN REDACTED]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN REDACTED]"),
    (re.compile(r"\b(?:\d[ -]?){13,19}\b"), "[CARD REDACTED]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL REDACTED]"),
    (re.compile(r"(?<!\d)(?:\+?1[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]\d{3}[ .-]\d{4}(?!\d)"),
     "[PHONE REDACTED]"),
    (re.compile(r"\b(password|passwd|pin|otp|verification code)\s*[:=]\s*\S+", re.I),
     r"\1: [REDACTED]"),
    (re.compile(r"\b(dob|date of birth|born)\s*[:=]?\s*\d{1,2}[/-]\d{1,2}[/-]\d{2,4}", re.I),
     r"\1: [REDACTED]"),
    (re.compile(r"\b(case|claim|account|member|policy)\s*(no\.?|number|#)?\s*[:#]?\s*"
                r"(?=[A-Z0-9-]*\d)[A-Z0-9][A-Z0-9-]{5,}\b", re.I),
     r"\1 number: [REDACTED]"),
    (re.compile(r"(?i)\b(phone|call|text|tel)\s*[:#]?\s*\d{10}\b"),
     r"\1: [PHONE REDACTED]"),
    (re.compile(r"(?i)\b(dob|date of birth|born)\s*[:=]?\s*"
                r"(?:January|February|March|April|May|June|July|August|"
                r"September|October|November|December)\s+\d{1,2},?\s+\d{4}"),
     r"\1: [REDACTED]"),
    (re.compile(r"(?i)\b(passport|driver'?s licen[cs]e|license|vin|medicaid id|medicare id)\s*(no\.?|number|#)?\s*[:#]?\s*[A-Z0-9][A-Z0-9-]{5,}\b"), r"\1 number: [REDACTED]"),
    (re.compile(r"(?i)\b(dob|date of birth|born)\s*[:=]?\s*\d{4}-\d{2}-\d{2}\b"), r"\1: [REDACTED]"),
    (re.compile(r"(?i)\b(name|full name)\s*[:=]\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3}\b"), r"\1: [REDACTED]"),
    (re.compile(r"(?i)\b\d{1,6}\s+[a-z]+(?:\s+[a-z]+)*\s+"
                r"(st|street|ave|avenue|rd|road|blvd|ln|lane|dr|drive|ct|court)\b\.?"),
     "[ADDRESS REDACTED]"),
    (re.compile(r"\b\d{1,6}\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+"
                r"(St|Street|Ave|Avenue|Rd|Road|Blvd|Ln|Lane|Dr|Drive|Ct|Court)\b\.?"),
     "[ADDRESS REDACTED]"),
]


def redact(text: str) -> str:
    """Strip identifiers that must never appear in public logs/issues."""
    if not text:
        return text or ""
    out = text
    for pattern, repl in _REDACTIONS:
        out = pattern.sub(repl, out)
    return out


def contains_sensitive(text: str) -> bool:
    return redact(text) != (text or "")
