# GitHub Actions Automation Plan

Bots serve accountability, not growth. Least-privilege permissions, public logs, no secrets/private data in workflows or issues.

## Live / planned
- Link check (weekly + manual): Markdown links, retries, tolerate 403/429 bot walls, fail on real breakage → correction issue.
- Guide freshness (monthly): open/reuse review issue listing guides; human/AI re-verifies rotating guide vs primary sources.
- Scrub check (on push/PR): grep for private-name/email/phone/address patterns and secret-like strings; fail closed. Allowlist legal terms (e.g. Weingarten rights).
- Schema validation: validate `agent/schemas/*.json` parse + example entries conform.
- Markdown lint + local-link resolution on PRs.
- Release packet (manual/tag): build dated zip of guides+toolkit, checksum, attach to release — successor seed bank.
- PDF/print build (manual): render trusted-door cards/guides for libraries; verify page count, no private data.
- Stale-claim reminder: guides carry re-check dates; workflow issues when a date passes.
- Issue triage labels: correction / resource / trusted-door templates auto-labeled; no auto-reply impersonating help, no auto-close of corrections.

## Never automate
Outreach sends, community posting, replies to people in crisis, Pattern Watch accusations, or merging guide changes without verification. Automation flags; judgment decides.

## Guardrails
Pin action versions, `permissions:` minimal per job, no `pull_request_target` with untrusted code, secrets only via GitHub secret store and never echoed, workflow changes reviewed like code.
