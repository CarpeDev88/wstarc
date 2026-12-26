# Branch protection / ruleset — apply in GitHub settings

Staging cannot change repository settings. Owner applies to `main` without locking out recovery:

- Require pull request before merging; require Code Owner review; dismiss stale approvals; require approval of most recent push where available.
- Require status checks: `validate`, CodeQL Python, CodeQL Actions. Require branches up to date before merge.
- Require conversation resolution; block force pushes and branch deletion; require linear history if compatible.
- Require signed commits only after owner signing is tested; do not enable blindly and lock out successor recovery.
- Restrict bypass to repository owner/admin emergency only; record every bypass in CORRECTIONS.md (claims, never people/case details).
- Enable Dependabot alerts/security updates, secret scanning + push protection, private vulnerability reporting.
- Actions policy: allow only GitHub-owned and verified/allow-listed actions; require full SHA pinning where available.
- Pages: deploy from protected `main`; review generated `index.html` diff in PRs.

Recovery: if rules block urgent correction, owner may bypass once, publish correction, then restore rules and log reason/date. Accuracy and safety outrank process theater.
