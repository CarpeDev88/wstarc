# Memory & Ledger Schemas (anonymized)

- [intake.schema.json](intake.schema.json) — minimum deadline-triage intake
- [ledger.schema.json](ledger.schema.json) — outreach/action ledger, no names
- [correction.schema.json](correction.schema.json) — public correction log entry
- [memory-note.schema.json](memory-note.schema.json) — durable lesson/fact with provenance

Rules: schemas hold categories and dates, not identities. Public versions must pass a scrub grep for names, emails, phones, addresses, account numbers before commit. Provenance: every memory note records source type and date; inference labeled as inference.
