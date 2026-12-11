from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from scout.fetch import Post


# A first run sends up to 30 posts; Claude Code took ~2 minutes for 21.
MODEL_TIMEOUT_SECONDS = 300


def build_model_input(post: Post) -> dict:
    return {
        "title": post.title,
        "text": post.text,
        "source": post.source,
        "link": post.link,
        "person": post.person,
    }


def score_with_claude(posts: list[Post], prompt_path: str) -> list[dict]:
    if not posts:
        return []

    prompt = Path(prompt_path).read_text(encoding="utf-8")
    payload = json.dumps([build_model_input(post) for post in posts], ensure_ascii=False)
    command = shutil.which("claude")

    if command:
        try:
            process = subprocess.run(
                [command, "-p", f"{prompt}\n\nCandidates:\n{payload}"],
                capture_output=True,
                text=True,
                timeout=MODEL_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired as error:
            raise RuntimeError(
                f"Claude Code timed out after {MODEL_TIMEOUT_SECONDS} seconds"
            ) from error
        if process.returncode != 0:
            detail = (process.stderr or process.stdout).strip()[-500:]
            raise RuntimeError(
                f"Claude Code exited with code {process.returncode}: {detail}"
            )
        return parse_model_json(process.stdout)

    fallback = os.getenv("ANTHROPIC_API_KEY")
    if fallback:
        raise RuntimeError("Haiku API fallback is configured for a future implementation; Claude Code is unavailable.")
    raise RuntimeError("No model available. Install Claude Code or configure the Haiku fallback.")


def parse_model_json(output: str) -> list[dict]:
    text = output.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        raise RuntimeError("Model did not return a JSON object")
    try:
        parsed = json.loads(text[start:end + 1])
    except json.JSONDecodeError as error:
        raise RuntimeError("Model returned invalid JSON") from error

    entries = parsed.get("entries", parsed if isinstance(parsed, list) else [])
    return entries if isinstance(entries, list) else []
