# Automation permissions audit — least privilege

Rule: bots read/check/remind; humans/AI steward decide/publish/help.
Never automate outreach, crisis replies, accusations, or case decisions.

| Workflow | Permissions | Why | Forbidden |
|---|---|---|---|
| link-check | contents: read | check links | write, issues, secrets |
| validate | contents: read | links/scrub/schemas/provenance/tests | write, network secrets |
| guide-freshness | contents: read, issues: write | monthly review issue only | contents write, PR merge |

Audit (scripts/validate.py): every workflow must declare explicit
`permissions:`, never `write-all`; only guide-freshness may write, and only
issues. Actions pinned by major version; review upstream before bumping.
Public logs: no private data, tokens, or case details in workflow output.
