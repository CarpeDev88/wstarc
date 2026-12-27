# Release notes — WSTARC organism v2.1 hardening (staging draft)

Date prepared: 2026-12-26. Staging notes; parent/steward publishes deliberately after upload verification.

## Added
- SHA-pinned GitHub Actions with version comments; checkout credentials not persisted. Pins reconciled Dec 26, 2026 to upstream Dependabot-merged versions verified by official tag lookup: checkout v7.0.1, setup-python v7.1.0, lychee-action v2.9.0, CodeQL action v4.39.7 (peeled commit).
- CODEOWNERS, Dependabot (Actions + pip), CodeQL Python/Actions workflow.
- Branch-protection/ruleset owner checklist with emergency correction recovery.
- Stronger validator: mutable action tags, credential persistence, dangerous triggers/expressions, shell download-pipe patterns, secret/private scrub, Pages accessibility/SEO checks.
- Accessible/SEO Pages index: landmarks, skip link, canonical/Open Graph/JSON-LD, robots.txt, sitemap.xml.

## Safety
- No private names, case details, secrets, or outside-guidance runtime dependency added.
- Guides remain general information, not legal/medical advice; provenance/expiry controls remain.

- Deadline intake form linked from README, Pages index, and issue contact links; blank issues disabled (privacy warnings + labels on every public issue); correction template lists all twelve guides.
- Trusted-doors kit (seven cards), wstarc_ai package, toolkit, and deterministic mission-ops automation: daily health/provenance/link/test/release check, deduped freshness/failure issues, issue triage, discussion routing. No LLM, secrets, spending, or autonomous outreach/merge.
- Release packet now includes the full organism: provenance.json, corrections, docs, tests, toolkit, and .github workflows/templates.

## Issue templates / Dependabot
- Blank issues are disabled in `.github/ISSUE_TEMPLATE/config.yml`; public issues must use Correction, Deadline resource, or Trusted door templates, each with privacy check and label. Personal deadlines route to the private intake form/email contact links, never a public blank issue.
- Dependabot covers GitHub Actions weekly and pip weekly. The pip manifest (`requirements.txt`) intentionally has no third-party dependencies (stdlib only), so pip Dependabot should be quiet/no-op until a real pinned dependency is added with license/security review.

## Verify before release
- Run validate + organism + toolkit + agent unittests; inspect Actions/CodeQL first runs after upload; confirm Pages canonical URL.
- Owner settings staging cannot set: enable Discussions (routing workflow is inert until then) and choose categories; Pages source = protected main; branch rules per docs/BRANCH-PROTECTION.md; Dependabot alerts, secret scanning/push protection, private vulnerability reporting.
- Expect a deduped freshness issue on early mission-ops runs: cards review_by 2027-01-25 is inside the 30-day warn window from Dec 26, 2026. That is the reminder working, not a failure; re-verify cards before that date.
- Scheduled workflows in public repos are disabled by GitHub after 60 days without repository activity; check monthly (docs/ALWAYS-WORKING.md).
