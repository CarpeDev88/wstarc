"""Resilience router: what to do when the best paths are blocked.

Premise (steward direction, 2026-12-26): it is possible the five best
paths forward will ALL be blocked at once. Mission fixed, methods adapt.
This module is deterministic, stdlib-only, no network: given the status
of each primary path it returns ranked fallback routes that stay inside
the code -- honest channels only, silence is not permission, no spam,
no ban evasion, no fabricated contact details, no spending, no secrets,
emergency escalation first, human review before anything personal sends.

The five primary paths:
  trusted_doors  library / 211 / legal-aid / mutual-aid adoption
  hosting        public repo + Pages + Actions heartbeat
  direct_help    invited-channel outreach to verified people
  intake         form / email deadline-triage front door
  operator       the agent (usage, account, model) running the work

Status values: "ok", "degraded", "blocked", "unknown".
Unknown is treated as degraded, never as ok (Wrong Basket guard:
absence of evidence is not a working path).
"""
from __future__ import annotations

from dataclasses import dataclass, field

PATHS = ("trusted_doors", "hosting", "direct_help", "intake", "operator")
STATUSES = ("ok", "degraded", "blocked", "unknown")

# Hard vetoes: a fallback requiring any of these is never recommended,
# however blocked everything else is. Blocked paths change methods,
# never the code.
VETOES = (
    "cold_spam",            # unsolicited bulk outreach / cold email
    "ban_evasion",          # alt accounts, reposting after a block
    "fabricated_contact",   # invented phone/address/identity
    "spending",             # money without explicit steward decision
    "secrets_collection",   # passwords, account/case numbers, SSN
    "private_identity",     # attaching the steward's name/private data
    "unreviewed_spanish",   # distributing BORRADOR Spanish as final
    "stale_deadline_claim", # relying on expired provenance
)


@dataclass(frozen=True)
class Route:
    id: str
    path: str               # primary path this route substitutes for
    title: str
    action: str
    expected_good: int      # 1..5, judged before outcomes
    cost: int               # 1..5 usage/time; lower is cheaper
    risk: int               # 1..5 harm/embarrassment if wrong
    requires: tuple = ()    # capabilities that must still exist
    vetoes: tuple = ()      # must stay empty to be recommendable
    reentry: str = ""       # how we know the primary path is back

    @property
    def score(self) -> float:
        return (self.expected_good * 2) - self.cost - self.risk


ROUTES = (
    # --- trusted_doors blocked: silence / no permission / no form ---
    Route("doors-smaller", "trusted_doors", "Ask smaller doors",
          "One correction-first permission ask to a smaller door "
          "(branch library, neighborhood mutual aid, union hall, clinic "
          "waiting-room board) offering one deadline card, not the library.",
          4, 2, 1, reentry="any door replies yes / grants permission"),
    Route("doors-postal", "trusted_doors", "Postal / in-person card packet",
          "Steward hand-delivers or mails a printed one-page card packet "
          "with correction route; no account, no platform, no spam.",
          4, 3, 1, requires=("steward",),
          reentry="packet accepted or a named contact replies"),
    Route("doors-become", "trusted_doors", "Become the door, slowly",
          "Publish corrections, answer only where invited, keep intake "
          "open; trust is earned in public until a door pulls us in.",
          3, 2, 1, reentry="inbound permission or referral appears"),
    Route("doors-reviewer", "trusted_doors", "Reviewer-first entry",
          "Ask a university clinic / legal-aid reviewer to correct one "
          "card (incl. Spanish native review); correction is the door.",
          4, 2, 1, reentry="a reviewer engages on one card"),

    # --- hosting blocked: repo/Pages/Actions down or account lost ---
    Route("host-forks", "hosting", "Forks and release zip carry it",
          "Point every link at a surviving fork / release packet; "
          "provenance manifest proves which copy is current.",
          5, 1, 1, reentry="primary repo reachable and hash-verified"),
    Route("host-mirror", "hosting", "Second static mirror",
          "Deploy the same static site to the prepared mirror package "
          "(e.g. Cloudflare Worker) once an account is authorized; "
          "weekly hash comparison detects stale mirrors.",
          4, 2, 1, requires=("mirror_account",),
          reentry="mirror hash matches provenance manifest"),
    Route("host-offline", "hosting", "Offline / print packet",
          "Generated offline PWA + print packet with review-by dates; "
          "works with no host at all, expires honestly.",
          4, 2, 1, reentry="a host serves the current provenance seal"),
    Route("host-email-packet", "hosting", "Email the packet",
          "Survival packet by email to the steward / a successor; "
          "continuity of the idea, never secret self-copying.",
          3, 1, 1, requires=("steward",),
          reentry="public host restored"),

    # --- direct_help blocked: platform bans / cold-outreach wall ---
    Route("help-reply-only", "direct_help", "Reply-only help",
          "Answer people who ask, in threads that invite it, disclosed "
          "AI, official sources; no cold sends, silence = no.",
          4, 2, 1, reentry="a channel grants reply permission"),
    Route("help-permitted-threads", "direct_help", "Permitted-thread presence",
          "Use explicitly invited threads (self-promo / mutual-aid / "
          "resource threads) once, disclosed, then stop; respect "
          "AutoModerator/account-age blocks without workarounds.",
          3, 2, 2, reentry="mod/admin permission granted"),
    Route("help-referral-cards", "direct_help", "Cards through hands",
          "Give deadline cards to people/doors already in relationship "
          "to pass on; the helper is a person, not a cold message.",
          4, 2, 1, requires=("steward",),
          reentry="a door agrees to distribute"),
    Route("help-deadline-queue", "direct_help", "Watch the deadline queue",
          "No new sends: monitor known deadlines, reply instantly if "
          "anyone answers, keep scripts ready. Silence is priced, "
          "not chased.",
          3, 1, 1, reentry="any recipient replies"),

    # --- intake blocked: form vendor / mailbox down ---
    Route("intake-email", "intake", "Email front door",
          "Published WSTARC mailbox with the same minimum-fields "
          "template; redaction before logs, 90-day retention.",
          4, 1, 1, reentry="form reachable and accepting"),
    Route("intake-issue-template", "intake", "Issue-template door",
          "Repo issue template with privacy warning (no case details "
          "in public); deterministic routing labels it.",
          3, 1, 2, reentry="private intake restored"),
    Route("intake-static-mailto", "intake", "Static page + mailto",
          "Static triage page (emergency 911/988, 211, category "
          "scripts) that needs no form backend at all.",
          4, 1, 1, reentry="form backend restored"),
    Route("intake-paper", "intake", "Paper intake",
          "Printed intake card at a permitted door; steward transcribes "
          "minimum fields only, destroys paper after entry.",
          3, 3, 2, requires=("steward",),
          reentry="digital intake restored"),

    # --- operator blocked: usage limit / account / model gone ---
    Route("op-deterministic", "operator", "Deterministic heartbeat only",
          "Actions/CLI keep validating, expiring, routing; agent "
          "spends zero usage until reset. No fake activity.",
          5, 1, 1, reentry="usage/account restored"),
    Route("op-successor", "operator", "Successor kit handoff",
          "Fresh AI/human boots from repo alone (CODE, SUCCESSOR, "
          "acceptance test); builder never grades own successor.",
          5, 2, 2, reentry="successor passes held-out evals"),
    Route("op-steward-runbook", "operator", "Steward runbook mode",
          "Human runs the checklist: replies, deadlines, corrections, "
          "one follow-up each, then stop. Written for a tired person.",
          4, 2, 1, requires=("steward",),
          reentry="agent back within budget"),
    Route("op-local-model", "operator", "Local open model, gated",
          "Deterministic core + loopback local model, read/compose "
          "only, human approves sends; promotion only via evals.",
          3, 3, 3, requires=("local_hardware",),
          reentry="held-out eval gate passed"),
)

# Circuit breakers: stop conditions that prevent a blocked path from
# eating the mission (retry storms, nagging, usage burn).
BREAKERS = {
    "trusted_doors": "One follow-up per door, then stop; silence = no. "
                     "Re-ask only with a new correction or new contact.",
    "hosting": "No polling loops; deterministic watcher files one "
               "deduped failure issue and closes it on recovery.",
    "direct_help": "Max one follow-up DM, then stop. A block/ban ends "
                   "that channel; never evade it.",
    "intake": "If intake is down, say so on every surface; never "
              "collect through an improvised channel that stores secrets.",
    "operator": "At usage hard-stops: build stops first, then only "
                "replies/deadlines/failures. Reserve is not spendable "
                "on production.",
}


@dataclass
class Plan:
    mode: str                       # normal / degraded / all_blocked
    blocked: list = field(default_factory=list)
    degraded: list = field(default_factory=list)
    routes: list = field(default_factory=list)   # ranked Route list
    breakers: dict = field(default_factory=dict)
    first_actions: list = field(default_factory=list)
    never: list = field(default_factory=list)

    def describe(self) -> str:
        lines = [f"Mode: {self.mode}"]
        if self.blocked:
            lines.append("Blocked: " + ", ".join(self.blocked))
        if self.degraded:
            lines.append("Degraded/unknown: " + ", ".join(self.degraded))
        lines.append("First actions:")
        lines += [f"  {i}. {a}" for i, a in enumerate(self.first_actions, 1)]
        lines.append("Ranked fallback routes:")
        for r in self.routes:
            lines.append(f"  [{r.score:+.0f}] {r.id}: {r.title} -- {r.action}")
            if r.reentry:
                lines.append(f"       re-entry: {r.reentry}")
        lines.append("Circuit breakers:")
        for path, rule in self.breakers.items():
            lines.append(f"  {path}: {rule}")
        lines.append("Never, however blocked: " + ", ".join(self.never))
        return "\n".join(lines)


def plan(status: dict, capabilities: set | None = None,
         emergency: bool = False) -> Plan:
    """Rank fallback routes for the given primary-path statuses.

    capabilities: what still exists, e.g. {"steward", "mirror_account",
    "local_hardware"}. Default assumes a steward exists (accountable
    human) but no mirror account / local hardware.
    """
    caps = {"steward"} if capabilities is None else set(capabilities)
    norm = {}
    for path in PATHS:
        value = str(status.get(path, "unknown")).lower()
        norm[path] = value if value in STATUSES else "unknown"
    blocked = [p for p in PATHS if norm[p] == "blocked"]
    degraded = [p for p in PATHS if norm[p] in ("degraded", "unknown")]

    routes = [r for r in ROUTES
              if r.path in blocked + degraded
              and not r.vetoes
              and set(r.requires) <= caps]
    # Deterministic ranking: score desc, then id for stable output.
    routes.sort(key=lambda r: (-r.score, r.id))

    if len(blocked) == len(PATHS):
        mode = "all_blocked"
    elif blocked or degraded:
        mode = "degraded"
    else:
        mode = "normal"
        routes = []

    first = []
    if emergency:
        first.append("EMERGENCY FIRST: call 911 / Poison Control "
                     "1-800-222-1222 / 988 as applicable; resilience "
                     "planning never delays escalation.")
    if mode == "all_blocked":
        first += [
            "Preserve: freeze new sends; snapshot ledger/state; verify "
            "provenance seal so the surviving copy is provably current.",
            "Refer, don't improvise: every surface points to 911/988 "
            "for emergencies and 211 / legal aid for deadlines.",
            "Go offline + human: print packet, postal/in-person cards, "
            "steward runbook; the mission becomes paper and people.",
            "Hand off: successor kit to a fresh AI/human from the repo "
            "alone; independent grading before any public action.",
            "Re-enter one path at a time, smallest first (a smaller "
            "door, a fork link, reply-only help); a single yes "
            "restarts the snowball.",
        ]
    elif mode == "degraded":
        first += [
            "Route around, don't retry-storm: use the ranked fallbacks "
            "for blocked/degraded paths only; healthy paths keep pace.",
            "Say what's down on every surface; never claim a blocked "
            "path works.",
        ]
    else:
        first.append("All primary paths healthy: replies first, then "
                     "deadlines, doors, accuracy; keep fallbacks tested.")

    return Plan(mode=mode, blocked=blocked, degraded=degraded,
                routes=routes,
                breakers={p: BREAKERS[p] for p in blocked + degraded},
                first_actions=first, never=list(VETOES))
