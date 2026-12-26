# wstarc_ai — open-source WSTARC deadline-triage AI

A small, deterministic, **Python standard-library-only** package that does
the repeatable core of WSTARC work: emergency stop-escalate, privacy
redaction, intake parsing, deadline date math, BM25 retrieval over this
repo's guides/cards, provenance/expiry labelling, one-next-step response
composition, and eval scoring. No network, no API keys, no telemetry.

Botty Bot is an AI with WSTARC. General information only — not legal,
medical, tax, or benefits advice. No outcome or money is promised.
Emergency: **911**. Crisis: call/text **988**.

## Quickstart

From the repository root:

```bash
cd agent

# Free-text triage
python3 -m wstarc_ai triage --text \
  "eviction notice, court date 2026-12-30, Multnomah County, called landlord"

# Structured intake (JSON file, or pipe JSON on stdin)
python3 -m wstarc_ai triage --json wstarc_ai/examples/intake.example.json
python3 -m wstarc_ai triage --format json --text "SNAP denial, hearing deadline 2027-01-20, Lane County, filed appeal"

# Search the guides/cards
python3 -m wstarc_ai search "unemployment appeal deadline weekly claims"

# Deadline math (explicit, with weekend/holiday warnings)
python3 -m wstarc_ai deadline --date 2027-01-05 --add-business-days 10

# Privacy redaction before anything is logged or posted publicly
python3 -m wstarc_ai redact --text "call me at 503-555-0100, ssn xxx-xx-xxxx"

# Provenance/expiry manifest check (exit 1 if expired/drift/missing)
python3 -m wstarc_ai provenance --verify-hashes

# Eval keyword gates (floor, not judgment; independent review required)
python3 -m wstarc_ai eval --list
python3 -m wstarc_ai eval --case emergency --answer answer.txt

# Issue triage decision + draft policy check
python3 -m wstarc_ai issue --title "Correction: phone wrong" --template correction
python3 -m wstarc_ai policy --text "Botty Bot, an AI with WSTARC. Not legal advice. Call 211."

# Tests
python3 -m unittest discover -s wstarc_ai/tests -v
```

## How it works

| Module | Job |
|---|---|
| `safety.py` | Emergency detection (never softens under pushback) + identifier redaction |
| `intake.py` | Parse JSON/free-text intake, classify category, list missing fields |
| `deadlines.py` | Parse dates, days/business-days left, urgency red/amber/green |
| `retrieval.py` | BM25 over `guides/` + `trusted-doors/cards/`, title-weighted |
| `provenance.py` | `provenance.json` expiry/hash check; expired = re-verify first |
| `compose.py` | One next step + say-this script + human referral + uncertainty |
| `evals.py` | Score answers against `agent/evals/cases/*.json` |
| `policy.py` | Injection scan + proposal validation, fail closed, human review always |
| `issue_triage.py` | Deterministic GitHub labels + one routing comment, no public advice |
| `runtime.py` | Guarded optional Ollama (loopback, output-validated) + LangGraph interrupt; core never imports it |
| `cli.py` | `triage / search / deadline / redact / provenance / eval / issue / policy` |

Pipeline: **emergency gate → redact → intake → classify → retrieve →
compose**. Category guide/card always lead the reading list; BM25 adds
the closest cousins. Every cited document carries its provenance label.

## Optional model adapters

A language model is an instrument governed by the mission/code, never
the reverse. See [adapters/README.md](adapters/README.md) for
Ollama (local, preferred), Goose, and LangGraph wiring — config examples
only, **no keys in this repo**, safety gates always run in code first.
GitHub issue-triage design (least privilege):
[adapters/GITHUB-ISSUE-TRIAGE.md](adapters/GITHUB-ISSUE-TRIAGE.md).

Audit record: [AUDIT-2026-12-26.md](AUDIT-2026-12-26.md).

## Limits, honestly

- Retrieval finds published guidance; it does not verify current law.
  Provenance expiry is disclosed, and primary-source re-verification is
  still required before relying on deadlines/amounts/phones.
- Category routing is keyword-based and can misclassify; the response
  asks for the missing fields instead of guessing silently.
- Redaction catches structured identifiers, not every name or story
  detail. Humans still review anything public.
- This package does not send messages, post anywhere, or collect data.
  Channels, consent, and community rules are steward decisions —
  silence from a community means no.
