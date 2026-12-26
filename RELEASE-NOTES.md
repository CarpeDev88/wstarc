# Release notes — WSTARC organism v2.1 hardening (staging draft)

Date prepared: 2026-12-26. Not published by this staging pass.

## Added
- SHA-pinned GitHub Actions with version comments; checkout credentials not persisted.
- CODEOWNERS, Dependabot (Actions + pip), CodeQL Python/Actions workflow.
- Branch-protection/ruleset owner checklist with emergency correction recovery.
- Stronger validator: mutable action tags, credential persistence, dangerous triggers/expressions, shell download-pipe patterns, secret/private scrub, Pages accessibility/SEO checks.
- Accessible/SEO Pages index: landmarks, skip link, canonical/Open Graph/JSON-LD, robots.txt, sitemap.xml.

## Safety
- No private names, case details, secrets, or outside-guidance runtime dependency added.
- Guides remain general information, not legal/medical advice; provenance/expiry controls remain.

## Verify before release
- Run validate + organism + agent unittests; inspect Actions/CodeQL first runs after upload; confirm Pages canonical URL.
