#!/bin/zsh
set -euo pipefail

# launchd starts jobs with a minimal PATH (/usr/bin:/bin:/usr/sbin:/sbin) and
# does not read ~/.zshrc, so add the folders where claude and Homebrew live.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

exec .venv/bin/python -m scout.main --root "$ROOT" 2>&1
