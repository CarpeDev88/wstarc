# Experimental humanity toolkit

Status: EXPERIMENTAL. Recorded mistakes are safer than hidden mistakes:
every module labels uncertainty, keeps provenance, and is correctable in
public. Nothing here is legal, medical, or benefits advice. A court,
agency, clinician, or qualified local helper controls a real case.

| Module | Outside-box idea | Safety gate |
|---|---|---|
| `deadline_simulator.py` | Play "what if I file late / mail adds days / office closed?" before panic | Hypothetical only; never invents a controlling deadline |
| `trusted_door_map.py` | Map data for doors people already trust | Only permission-granted doors shown by default; expiry required |
| `correction_bounty.py` | Bounty with no money: credit, points, public thanks | Primary source required; duplicate and gaming checks |
| `chapter_fork.py` | Fork a local chapter like software | Locale, reviewer, expiry, and correction route required |
| `offline/` | Offline PWA and print packet for no-signal moments | Generated from dated sources; stale warning baked in |
| `accessibility_spanish_workflow.py` | Accessibility and Spanish parity as code checks | Spanish stays BORRADOR until native review |
| `pattern_watch_schema.py` | Institutional pattern dataset, not people | Evidence, independence, status, and response opportunity required |

Run tests from repository root:

```bash
python3 -m unittest discover -s toolkit/tests -v
python3 scripts/validate.py
```

Design rules: deterministic first, no network, no telemetry, no private
case details, smallest sufficient tool, human referral beats cleverness.
