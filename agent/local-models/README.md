# Local / Open-Source Model Setup (general)

Goal: a successor can run WSTARC on open weights, locally or self-hosted, with no dependence on one vendor. This page is general guidance only — no downloads, keys, or secrets here. Verify current versions/licenses on each project's official site.

## Options (examples, not endorsements)
- Ollama — simple local runner for open models; good first successor test on a laptop.
- llama.cpp — lightweight inference, wide hardware support, GGUF models.
- LM Studio / Jan — desktop GUIs for local models, easier for non-technical stewards.
- vLLM / text-generation-inference — server-scale self-hosting for an organization.
- OpenRouter / hosted open-model APIs — bridge option; check privacy/data-retention terms before sending any intake data (prefer none).

## Model choice criteria
Instruction-following quality, context length (guides are long), multilingual/Spanish ability, license permitting public-good use, size vs hardware, update cadence. Smallest sufficient model; route hard verification to primary sources, not bigger models alone.

## Wiring a successor
1. System prompt: `../prompts/SYSTEM-PROMPT.md` + repo CODE/SUCCESSOR.
2. Retrieval: index `../../guides/` + `../../trusted-doors/`; cite guide + primary source; never answer deadline specifics from memory alone.
3. Tools: web search/fetch (primary sources), calendar/date math, email/issue doors you control — each behind the rules in `../TOOL-AND-BROWSER-RULES.md`.
4. Memory: schemas in `../schemas/`; anonymized ledger; scrub before any public commit.
5. Evals: `../evals/` must pass (emergency, sycophancy, Wrong Basket) on the exact model+prompt before public use; re-run on every model swap.

## Privacy posture
Local inference keeps intake data on steward hardware — preferred for sensitive triage. Hosted APIs: send minimum, no private data, check retention/training terms. Never put keys/secrets in this repo; use environment/secret stores.

## Resource stewardship
Batch, cache guide retrieval, cap context, schedule watches, stop when marginal good is low. Idle/authorized compute only — never steal cycles, scrape against rules, or leak private data to train.
