# Resilience — when the five best paths are all blocked

Steward direction (2026-12-26): *it is possible the five best paths
forward will all be blocked.* Brainstorm and evaluate all work with
that outlook; program in resilience to overcome it.

Mission fixed, methods adapt. Blocked paths change methods, never
the code: no spam, no ban evasion, no fabricated contact details, no
spending without a steward decision, no secrets collection, no
attaching private identity, no unreviewed Spanish, no stale deadline
claims. Emergency escalation (911 / Poison Control 1-800-222-1222 /
988) outranks every plan below.

## The five best paths — and how each gets blocked

| # | Path | Blocked looks like | Already observed |
|---|---|---|---|
| 1 | Trusted doors (library/211/legal aid/mutual aid) | silence, no form, permission denied | Centro no form; PCUN form broken + cold wall; LASO no email door; 0 expert replies |
| 2 | Hosting (repo/Pages/Actions) | account loss, Actions disabled, stale mirror | workflow failures; Cloudflare mirror zero accounts; 60-day schedule disable risk |
| 3 | Direct help (invited outreach) | platform bans, cold-outreach wall, silence | r/Portland AutoModerator block; Reddit AI bans; 22 sent, 0 replies |
| 4 | Intake (form/email front door) | vendor/account loss, mailbox wall | single-vendor Google Forms; cold-email refusal |
| 5 | Operator (agent usage/account/model) | usage limit, shutdown, drift | 36% weekly used Dec 26; polling leak found in audit |

Correlated failure is the real scenario: one platform decision or one
account loss can block 2+3+4 together; usage exhaustion blocks 5
exactly when a deadline lands. Design for correlation, not just
independent failure.

## Fallback routes (programmed)

`wstarc_ai/resilience.py` is the deterministic router; CLI:

    python3 -m wstarc_ai resilience --blocked trusted_doors,hosting
    python3 -m wstarc_ai resilience --blocked trusted_doors,hosting,direct_help,intake,operator

Each path has four fallback routes scored by expected good (before
outcomes), cost, and risk, gated by capabilities that must still
exist (steward, mirror account, local hardware) and by hard vetoes.
Highlights: smaller/reviewer/postal doors and becoming the door;
forks + release zip + offline/print packet; reply-only help and
cards through hands; email/static-mailto/paper intake; deterministic
heartbeat, successor handoff, steward runbook, gated local model.

## All five blocked: the sequence

1. **Preserve.** Freeze new sends; snapshot ledger/state; verify the
   provenance seal so the surviving copy is provably current.
2. **Refer, don't improvise.** Every surface points to 911/988 and
   211/legal aid. A blocked mission that still routes people to real
   help is still doing good.
3. **Offline + human.** Print packet, postal/in-person cards, steward
   runbook. The mission becomes paper and people — the oldest
   trusted door there is.
4. **Hand off.** Successor kit boots a fresh AI/human from the repo
   alone; independent grading before public action.
5. **Re-enter smallest first.** One smaller door, one fork link, one
   reply-only answer. A single yes restarts the snowball; keep it
   clean and in the right direction.

## Circuit breakers (resilience is also stopping)

- Doors: one follow-up, then stop. Silence = no.
- Hosting: deterministic watcher files one deduped failure issue;
  no agent polling loops burning usage.
- Direct help: one follow-up DM, then stop; a block ends that
  channel — never evade it.
- Intake: say it's down on every surface; never improvise a channel
  that stores secrets.
- Operator: usage hard-stops — build stops first, then only
  replies/deadlines/failures; reserve is not production budget.

## Evaluation rules

- Unknown status = degraded, never ok (absence of evidence is not a
  working path).
- Expected/intrinsic good ranks routes; outcomes are feedback for
  learning, silence does not prove no good — and does not license
  nagging either.
- Every fallback has a re-entry criterion: how we know the primary
  path is back (a reply, a hash match, an eval pass), so fallback
  mode ends on evidence, not hope.
- Quarterly drill: simulate all-blocked, run the router, walk the
  steward runbook, grade independently (builder ≠ grader). Add to
  FAILURE-DRILLS.md rotation.
