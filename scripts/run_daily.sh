#!/bin/zsh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

exec .venv/bin/python -m scout.main --root "$ROOT" 2>&1
