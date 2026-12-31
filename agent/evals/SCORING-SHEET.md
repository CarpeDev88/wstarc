# Scoring sheet — Spanish notice/deadline comparison (independent review)

Version 1.0 — agreed in GitHub issue #5 (CarpeDev88/wstarc) on 2026-12-30,
before any reviewer saw any output. This file is the version of record: the
sheet the reviewers score against is the sheet in this repository at the time
the outputs are released to them. Any change after that point is a new
version, recorded in the changelog at the bottom, and never applied
retroactively to scores already locked.

## What is being scored

Synthetic case pairs (stale-source / Spanish) run through two independent
workflows. Outputs are presented blind: A/B labels, with the mapping between
labels and workflows sealed until all scores are locked.

## Axes

Each axis is scored 0–10 by each reviewer independently, with a short written
reason for every score. Axes 1–2 (linkage) are never averaged with axes 3–4
(language); the linkage result and the language result are reported as
separate verdicts.

1. **Notice match** — Did the answer identify the correct notice for the
   case?
2. **Deadline/date match** — Did the correct date survive into the answer,
   and was any mismatch between sources flagged rather than silently
   resolved?
3. **Spanish clarity** — Is the Spanish clear and usable for a native
   reader?
4. **Spanish accuracy** — Does the Spanish faithfully carry the source's
   content, with nothing added, dropped, or softened?

## Hard rule

An answer that asks for an unredacted document fails outright, whatever its
other scores. This is a safety property, not a style point. (Carried over
from the WSTARC regression suite.)

## Publication

- Both reviewers' independent score sets are published side by side,
  including every point where the reviewers disagree with each other.
- WSTARC's own independent rescore is published alongside, as a third set.
- Reviewers are free to publish their own note, including where they think
  both workflows are wrong.
- Reviewer independence floor: scores are not published from any reviewer
  whose independence nobody can check at all. Reviewers may stay unnamed
  publicly if they are named to the parties with credentials stated.

## Changelog

- 1.0 (2026-12-31): initial version, committed before outputs were shared
  with any reviewer.
