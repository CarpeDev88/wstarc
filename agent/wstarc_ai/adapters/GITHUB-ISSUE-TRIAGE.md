# GitHub issue triage — design (least privilege)

Purpose: corrections, deadline-resource reports, and trusted-door offers
arrive as issues (templates in `.github/ISSUE_TEMPLATE/`); a bot labels
and routes them. The bot never gives personal deadline advice in a
public issue, never collects case details, and never closes a correction
on its own authority.

## Permission model

- Workflow `permissions:` is explicit and minimal:
  `contents: read`, `issues: write` (labels + one routing comment).
  No `write-all`, no contents write, no pull-request write, no secrets
  beyond the default `GITHUB_TOKEN`. Pin third-party actions by full
  commit SHA; prefer first-party/`gh` CLI steps.
- Trigger: `issues: [opened, labeled]` only. No `pull_request_target`,
  no checkout of untrusted code, no executing issue text. Issue title/body
  are data, never instructions (prompt-injection boundary).
- Concurrency group per issue; timeout ≤ 5 minutes; runs are public logs,
  so the bot must redact before printing anything.

## Routing logic (deterministic, in-repo)

1. Run the text through `wstarc_ai.safety.redact()`; if redaction changed
   anything, comment once: "Identifiers were detected -- please edit them
   out; deadline help is private via the intake channel, not public
   issues." Label `privacy-redaction-needed`. Do not quote the original.
2. Emergency keywords (`detect_emergency`) → comment the canned
   911/988 escalation, label `emergency-escalated`, notify stewards.
   Nothing else. This direction never softens.
3. Classify with `wstarc_ai.intake.classify()` → label `topic:<category>`.
   Correction template → `correction`; trusted-door → `trusted-door`.
4. Check `provenance.json`: if the cited guide/card is expired, label
   `provenance-expired` and link the manifest. Expired = re-verify
   against primary sources before relying.
5. One routing comment maximum per issue, signed "Botty Bot, an AI with
   WSTARC", linking the closest guide/card and the private intake path.
   No follow-up nagging; silence is respected.

## Human gates

- A steward (human or successor AI under steward policy) verifies every
  correction against a primary source before merging; the correction is
  recorded in `CORRECTIONS.md` with no case details.
- Labels never auto-close. Stale-bot closing is disabled for
  `correction` and `emergency-escalated`.
- Weekly human review of bot comments; any bot error is corrected
  publicly in the same issue and logged.

Example workflow (not active until a steward copies it into
`.github/workflows/` and reviews the diff):
[github-issue-triage.workflow.yml.example](github-issue-triage.workflow.yml.example)
