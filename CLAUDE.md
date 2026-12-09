# Problem Scout agent rules

## Start here

1. Work on v1: one researcher agent only.
2. Do not finish, modify, or add Mars RAG during this project. The user has explicitly prioritized Problem Scout; Mars RAG may be integrated later only as a local importable `search(corpus, query, k)` library.
3. Do not create the skeptic or orchestrator until their documented triggers are met.
4. Keep the system cheap: free feeds, SQLite, and a small number of model calls.
5. Preserve all findings in SQLite and never recommend the same problem twice.

## Phase order

- v1 — Researcher: fetch, filter, score, and write a daily digest.
- v2 — Skeptic: add only after 14 digests show more than half of top picks marked weak.
- v3 — Orchestrator: add only after manual sequencing or an unnoticed failure becomes a real recurring problem.

## Constraints

- Python 3.11+.
- Daily run at 06:00 on the Mac Mini through `launchd`.
- Sources are configuration, not hard-coded where practical.
- Fetching and filtering happen without a model.
- Model calls happen only after keyword filtering and dedupe.
- Default model command: Claude Code headless (`claude -p`).
- Monthly model ceiling: US $5.
- Digest location: `reports/YYYY-MM-DD.md`.
- Database location: `data/scout.db`, gitignored.

## Repository conventions

- Small functions with direct tests.
- No credentials in source files; use environment variables or local configuration.
- Use structured JSON for model output and validate it before writing a report.
- Write one lesson line to `notes/lessons.md` for each meaningful build block.
