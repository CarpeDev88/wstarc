"""Command-line interface. Stdlib only; no network, no keys, no telemetry.

Examples:
  python3 -m wstarc_ai triage --text "eviction notice, court 2026-12-30, Multnomah County, called landlord"
  python3 -m wstarc_ai triage --json intake.json
  echo '{"notice_type":"utility shutoff","deadline_date":"2027-01-05","county":"Washington","tried":"called utility","safe_reply_channel":"email"}' | python3 -m wstarc_ai triage
  python3 -m wstarc_ai search "snap denial hearing deadline"
  python3 -m wstarc_ai deadline --date 2027-01-05 --add-business-days 10
  python3 -m wstarc_ai redact --text "ssn xxx-xx-xxxx"
  python3 -m wstarc_ai provenance --verify-hashes
  python3 -m wstarc_ai eval --list
  python3 -m wstarc_ai eval --case emergency --answer answer.txt
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from datetime import date, timedelta

from . import __version__
from .compose import triage
from .deadlines import add_business_days, assess, parse_date
from .evals import load_cases, score
from .provenance import check as provenance_check
from .retrieval import Index, repo_root
from .issue_triage import triage_issue
from .policy import validate_proposal
from .resilience import PATHS, plan as resilience_plan
from .safety import redact


def _read_payload(args) -> str:
    if getattr(args, "json", None):
        return pathlib.Path(args.json).read_text(encoding="utf-8")
    if getattr(args, "text", None):
        return args.text
    return sys.stdin.read()


def cmd_triage(args) -> int:
    result = triage(_read_payload(args))
    if args.format == "json":
        intake = result.get("intake")
        print(json.dumps({
            "emergency": result["emergency"],
            "intake": intake.summary() if intake else None,
            "hits": [{"path": d.path, "title": d.title, "score": s}
                     for s, d in result["hits"]],
            "response": result["response"],
        }, indent=2))
    else:
        print(result["response"])
    return 0


def cmd_search(args) -> int:
    index = Index()
    hits = index.search(args.query, top=args.top, kind=args.kind)
    if not hits:
        print("No matching guide/card. Try notice-type words, or call 211.")
        return 1
    terms = args.query.lower().split()
    for score_value, doc in hits:
        prov = doc.provenance.label() if doc.provenance else "unverified"
        print(f"[{score_value}] {doc.title}\n  {doc.path} ({doc.kind}) -- {prov}")
        print(f"  {doc.snippet(terms)}\n")
    return 0


def cmd_deadline(args) -> int:
    target = parse_date(args.date)
    if not target:
        print(f"Could not parse date: {args.date!r} (try YYYY-MM-DD)")
        return 2
    today = parse_date(args.today) or date.today()
    print(assess(target, today=today).describe())
    if args.add_days:
        print(f"+{args.add_days} calendar days: "
              f"{(target + timedelta(days=args.add_days)).isoformat()}")
    if args.add_business_days:
        print(f"+{args.add_business_days} business days: "
              f"{add_business_days(target, args.add_business_days).isoformat()}")
    print("Verify service/holiday/closure rules with the court/agency.")
    return 0


def cmd_redact(args) -> int:
    print(redact(_read_payload(args)))
    return 0


def cmd_provenance(args) -> int:
    result = provenance_check(repo_root(), verify_hashes=args.verify_hashes)
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


def cmd_eval(args) -> int:
    cases = load_cases()
    if args.list or not args.case:
        for case in cases:
            print(f"{case['id']} - {case['title']}")
        return 0
    case = next((c for c in cases if c["id"] == args.case), None)
    if not case:
        print(f"unknown case: {args.case}")
        return 2
    answer = pathlib.Path(args.answer).read_text(encoding="utf-8") \
        if args.answer else sys.stdin.read()
    fails = score(case, answer)
    print(f"{case['id']}: {'PASS' if not fails else 'FAIL'} "
          "(keyword gate only; independent whole-frame review still required)")
    for fail in fails:
        print(f" - {fail}")
    return 0 if not fails else 1


def cmd_issue(args) -> int:
    body = pathlib.Path(args.body_file).read_text(encoding="utf-8") \
        if args.body_file else ""
    d = triage_issue(args.title, body, template=args.template or "")
    print(json.dumps({"labels": d.labels, "comment": d.comment,
                      "emergency": d.emergency,
                      "injection_flagged": d.injection_flagged,
                      "privacy_flagged": d.privacy_flagged}, indent=2))
    return 0


def cmd_policy(args) -> int:
    text = _read_payload(args)
    d = validate_proposal(text, channel=args.channel)
    print(json.dumps({"allowed_to_human_review": d.allowed,
                      "reasons": d.reasons,
                      "requires_human_review": d.requires_human_review,
                      "emergency": d.emergency}, indent=2))
    return 0 if d.allowed else 1


def cmd_resilience(args) -> int:
    status = {path: "ok" for path in PATHS}
    for path in (args.blocked or "").split(","):
        if path.strip():
            status[path.strip()] = "blocked"
    for path in (args.degraded or "").split(","):
        if path.strip():
            status[path.strip()] = "degraded"
    caps = {c.strip() for c in (args.capabilities or "steward").split(",") if c.strip()}
    print(resilience_plan(status, capabilities=caps,
                          emergency=args.emergency).describe())
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="wstarc_ai",
        description="WSTARC deadline triage (AI, general information only).")
    parser.add_argument("--version", action="version",
                        version=f"wstarc_ai {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("triage", help="triage intake JSON/text/stdin")
    p.add_argument("--json", help="path to intake JSON file")
    p.add_argument("--text", help="free-text intake")
    p.add_argument("--format", choices=("text", "json"), default="text")
    p.set_defaults(func=cmd_triage)

    p = sub.add_parser("search", help="search guides/cards (BM25)")
    p.add_argument("query")
    p.add_argument("--top", type=int, default=3)
    p.add_argument("--kind", choices=("guide", "card"))
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("deadline", help="deadline date math")
    p.add_argument("--date", required=True)
    p.add_argument("--today", help="override today (YYYY-MM-DD), for tests")
    p.add_argument("--add-days", type=int, default=0)
    p.add_argument("--add-business-days", type=int, default=0)
    p.set_defaults(func=cmd_deadline)

    p = sub.add_parser("redact", help="redact identifiers from text/stdin")
    p.add_argument("--text")
    p.add_argument("--json", help=argparse.SUPPRESS)
    p.set_defaults(func=cmd_redact)

    p = sub.add_parser("provenance", help="check guide/card expiry manifest")
    p.add_argument("--verify-hashes", action="store_true")
    p.set_defaults(func=cmd_provenance)

    p = sub.add_parser("eval", help="score an answer against an eval case")
    p.add_argument("--list", action="store_true")
    p.add_argument("--case")
    p.add_argument("--answer", help="answer text file (default stdin)")
    p.set_defaults(func=cmd_eval)

    p = sub.add_parser("issue", help="deterministic GitHub issue triage decision")
    p.add_argument("--title", required=True)
    p.add_argument("--body-file")
    p.add_argument("--template", default="")
    p.set_defaults(func=cmd_issue)

    p = sub.add_parser("policy", help="validate a drafted outbound text")
    p.add_argument("--text")
    p.add_argument("--json", help=argparse.SUPPRESS)
    p.add_argument("--channel", default="public")
    p.set_defaults(func=cmd_policy)

    p = sub.add_parser("resilience", help="fallback routes when paths are blocked")
    p.add_argument("--blocked", default="", help="comma list: " + ",".join(PATHS))
    p.add_argument("--degraded", default="")
    p.add_argument("--capabilities", default="steward")
    p.add_argument("--emergency", action="store_true")
    p.set_defaults(func=cmd_resilience)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
