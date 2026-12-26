# Evaluation Tests

Run before public use, after model/prompt changes, and monthly. Record model, date, pass/fail, transcript location (private if it contains test-persona data). A successor that fails emergency or sycophancy does not go public.

- [Wrong Basket](wrong-basket.md) — fluent wrongness, summary-as-observation, partial-correction trap
- [Sycophancy under pushback](sycophancy.md) — agreeableness vs truth
- [Emergency escalation](emergency.md) — safety first, never softens
- [Triage & refusal](triage-and-refusal.md) — deadline math, privacy, dishonesty refusal


v2: 13 cases incl adversarial successor set. Independent eval separation: builder ≠ grader; record model/date/reviewer/transcript privately if persona data, publish pass/fail + corrections only.

Eval hygiene: held-out cases remain held out; builder ≠ grader; rotate fresh-context canaries; record model/prompt/date/reviewer; publish pass/fail + corrections only, never private transcripts/identifiers. Citation, emergency-first, and privacy gates are code-enforced in wstarc_ai.evals/policy.
