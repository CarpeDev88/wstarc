# Scripts — successor organism v2
- `python3 scripts/build_site.py` — regenerate Pages-ready `index.html` from guides/cards.
- `python3 scripts/provenance.py [--build] [--today YYYY-MM-DD] [--strict-expiry]` — provenance/expiry manifest checker; EXPIRED = do not rely on deadlines.
- `python3 scripts/validate.py` — now also workflows least-privilege + provenance — local links, schema fixtures, scrub/secrets. Supply private forbidden terms out-of-band: `WSTARC_FORBIDDEN_TERMS="name1,name2" python3 scripts/validate.py` (never commit private names).
- `python3 scripts/build_release.py [--date YYYY-MM-DD]` — deterministic `dist/wstarc-release-<date>.zip` + `.sha256`, manifest inside.
- `python3 scripts/eval_runner.py --init` — write eval checklist; `--case emergency --answer file.txt` — keyword-gate score (floor, not judgment).
- Tests (126 total, run all three): `python3 -m unittest discover -s tests -v` (organism/mission-ops/stewardship, 34); `python3 -m unittest discover -s toolkit/tests -v` (17); from `agent/`: `python3 -m unittest discover -s wstarc_ai/tests -v` (75 — fails with `ModuleNotFoundError: wstarc_ai` if run from repo root without `PYTHONPATH=agent`).
No secrets, no network, stdlib only.
- `python3 scripts/mission_ops.py health|issue-event|discussion-event|workflow-run-event|failure|recover|freshness-issue` — deterministic always-working automation; see `docs/ALWAYS-WORKING.md`.
