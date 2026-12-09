# Problem Scout

Problem Scout is a daily researcher that finds 3–5 real, buildable problems for a Raspberry Pi, robot, drone, or small script.

## v1 scope

One researcher agent:

1. Fetches free RSS and Hacker News Ask feeds.
2. Keeps problem-shaped posts with a plain keyword filter.
3. Deduplicates against the SQLite memory.
4. Sends only a small candidate set to Claude Code headless.
5. Writes `reports/YYYY-MM-DD.md`.

The skeptic and orchestrator are intentionally not active yet.

## Setup

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

## Run

```sh
.venv/bin/python -m scout.main --root "$PWD"
```

To schedule it on macOS:

```sh
cp scripts/com.problem-scout.daily.plist "$HOME/Library/LaunchAgents/"
launchctl bootstrap gui/$(id -u) "$HOME/Library/LaunchAgents/com.problem-scout.daily.plist"
```

## Test

```sh
.venv/bin/python -m pytest
```

## Mars RAG boundary

Mars RAG is not required for v1. Problem Scout currently uses a small local BM25 implementation for dedupe. Once Mars RAG exposes `search(corpus, query, k)`, replace the import in `scout/main.py` and keep the same SQLite corpus boundary.
