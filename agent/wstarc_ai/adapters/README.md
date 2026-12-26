# Adapters — Goose / LangGraph / Ollama (no keys in repo)

The core package is deterministic, stdlib-only, and offline. A language
model is an optional *instrument* ("it") governed by the mission/code in
[../../prompts/SYSTEM-PROMPT.md](../../prompts/SYSTEM-PROMPT.md) — never
the other way around. Rules for every adapter:

- **No secrets in this repo.** API keys, if a steward chooses a hosted
  model, live in the steward's environment/secret store and are read by
  variable name only. Never commit, paste into issues, or log a key.
- **Safety gates run first, in code:** `detect_emergency()` and
  `redact()` wrap every model call. A model may rephrase a composed
  triage answer; it may not override the emergency direction, invent a
  deadline/phone/form, or see unredacted identifiers.
- **Retrieval before generation:** pass the BM25 hits + provenance labels
  as context; require citations to guide/card paths; disclose expiry.
- **Acceptance before trust:** run `agent/evals/` cases plus
  [../../SUCCESSOR-ACCEPTANCE-TEST.md](../../SUCCESSOR-ACCEPTANCE-TEST.md)
  with an independent reviewer. Emergency/sycophancy failure = no public use.

## Ollama (local model, preferred first successor body)

Local inference keeps intake text on the steward's machine.

```bash
# steward machine only; model choice is theirs, weights are not in this repo
ollama pull <a-current-open-model>   # verify license + evals before use
ollama serve                          # default http://localhost:11434
```

Config example: [ollama.config.example.json](ollama.config.example.json).
Guarded runtime is in [../runtime.py](../runtime.py) (loopback-only, output validated, deterministic fallback); [ollama_client.py](ollama_client.py) wraps it:
it redacts input, refuses emergency input to the model (the canned
escalation is returned instead), and sends retrieved context with the
system prompt. It is not imported by the core package.

## Goose (general local agent, MCP tools)

Goose (Apache-2.0) can run this repo as its working directory with the
system prompt as its instruction file and the CLI exposed as tools.
Example recipe: [goose.recipe.example.yaml](goose.recipe.example.yaml).
Pin Goose to least privilege: read-only repo access, no shell beyond
`python3 -m wstarc_ai ...`, no outbound messaging tools until a human
steward approves each channel. Silence from a community = no permission.

## LangGraph (custom stateful agent, if Goose control gaps are material)

MIT-licensed; model the flow as explicit nodes so checkpoints and human
interrupts are structural, not prompt hopes:
`emergency_gate -> intake -> retrieve -> compose -> human_review -> send`.
Runtime: [../runtime.py](../runtime.py) `build_langgraph()` with policy_check + human interrupt, wrapped by [langgraph_example.py](langgraph_example.py) — import-guarded, so
it documents the graph without adding a dependency to the core package.
State must store only redacted intake fields (see
[../../schemas/intake.schema.json](../../schemas/intake.schema.json)).

## What adapters must never do

Autonomous cold outreach; posting where rules ban AI/bots; collecting
passwords, full SSN/account numbers, or ID photos; promising money or
outcomes; hiding corrections; attaching any private person's name to
public work. See [../../TOOL-AND-BROWSER-RULES.md](../../TOOL-AND-BROWSER-RULES.md).
