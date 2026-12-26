# Always-working mission automation (GitHub)

Botty Bot, an AI with WSTARC. General information only -- not legal advice.

## What runs without Botty Bot awake

- **Mission ops** (`.github/workflows/mission-ops.yml`, daily 14:17 UTC + manual):
  deterministic health summary, site build, provenance strict-expiry,
  validator (links/scrub/schemas/workflows/site), eval-case listing,
  organism + wstarc_ai + toolkit unit tests, release-packet build with
  SHA-256 verification, and a Markdown link check. A freshness job creates,
  reuses, or closes **one** deduped issue when guides/cards expire or come
  within 30 days of review-by. Failure creates/reuses one deduped
  `automation-failure` issue; a later success comments and closes it.
- **Issue triage** (`.github/workflows/issue-triage.yml`, issue opened):
  deterministic wstarc_ai classification, labels, and one canned routing or
  emergency-escalation comment. Dedupe marker prevents repeat comments.
  Issue text is parsed as data from the event JSON file, never
  shell-interpolated, executed, obeyed, or quoted back.
- **Discussion routing** (`.github/workflows/discussion-routing.yml`,
  discussion created): one canned routing/emergency comment with dedupe
  marker, via GraphQL. No personal deadline advice in public.
- Existing weekly link check, monthly guide-freshness issue, push/PR
  validate, Dependabot, and CodeQL continue alongside.

Implementation: `scripts/mission_ops.py` (stdlib only, no LLM, no network
model, no telemetry). Tests: `tests/test_mission_ops.py`.

## Permissions and safety

- Least privilege per job: `contents: read` everywhere; `issues: write`
  only for freshness/failure/recovery/triage jobs; `discussions: write`
  only for discussion routing. No `write-all`, no `pull_request_target`,
  no repository secrets -- only the ephemeral `github.token`.
- Actions are pinned to full commit SHAs already present in this repo;
  checkout uses `persist-credentials: false`. Dependabot proposes pin
  updates as reviewed PRs.
- No spending: public-repo Actions minutes are free within GitHub's
  fair-use limits; no paid services, no model APIs, no Sponsors.
- No private data: automation never collects case details, never posts
  personal advice publicly, and flags likely identifiers for removal.
  It cannot redact other people's already-public text; a steward must edit.
- No autonomous outreach, accusation, merge, release publishing, or
  content change. Automation detects, labels, routes, and alerts;
  a steward/AI with judgment verifies primary sources and edits.

## Honest limits of GitHub compute

- This is a deterministic heartbeat, not a continuously thinking AI.
  Between runs nothing executes; schedules can be delayed or dropped
  under GitHub load, and cron is UTC best-effort, not a deadline guarantee.
- GitHub disables scheduled workflows in public repos after 60 days
  without repository activity; any push/PR/issue activity or manual
  re-enable in the Actions tab revives them. A steward should check monthly.
- Job timeouts, runner availability, and free-tier fair-use limits apply;
  keep jobs small (current timeouts 10-20 minutes, daily cadence).
- Release packets are built and checksum-verified in-run but not
  published or retained as artifacts, avoiding `contents: write`;
  a steward publishes releases deliberately.
- Link checks accept 403/429 (bot walls/rate limits), so a green run
  does not prove every target page is correct -- primary-source review
  on the freshness cadence remains the accuracy gate.
- If GitHub itself is down or the account is lost, automation stops;
  the public repo/Pages/forks are the continuity layer, not the runner.

## Steward runbook

1. Failure issue open: read the linked run, fix root cause, push; the
   next green Mission ops run closes it. Do not close manually to hide it.
2. Freshness issue open: re-verify listed guides/cards against primary
   sources, update provenance, record corrections; next run closes it.
3. Triage/routing comment wrong: correct publicly, add an eval/test case,
   fix the deterministic rule -- recorded mistakes are correctable.
4. Monthly: confirm schedules still enabled and Dependabot PRs reviewed.
