from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import yaml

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


def load_rubric(path: str) -> list[dict]:
    """Read rubric questions from YAML as [{"name": ..., "question": ...}].

    Raises:
        ValueError: if an item is missing its name or question.
    """
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    rubric = data.get("scores", [])
    for item in rubric:
        if not item.get("name") or not item.get("question"):
            raise ValueError(f"Rubric item needs a name and a question: {item}")
    return rubric


def rubric_block(rubric: list[dict]) -> str:
    """Format rubric questions for the prompt, one per line."""
    lines = [f"- {item['name']}: {item['question']}" for item in rubric]
    return "Rubric (score each from 1 to 5):\n" + "\n".join(lines)


def load_kit(path: str) -> dict:
    """Read the owned-hardware list: {"owned": [...], "not_owned": [...]}.

    Raises:
        ValueError: if the file has no non-empty "owned" list.
    """
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data.get("owned"), list) or not data["owned"]:
        raise ValueError(f"Kit file needs a non-empty 'owned' list: {path}")
    return {"owned": data["owned"], "not_owned": data.get("not_owned") or []}


def kit_block(kit: dict) -> str:
    """Format the kit list for the prompt."""
    lines = ["Kit list (hardware the owner already has):"]
    lines += [f"- {item}" for item in kit["owned"]]
    if kit["not_owned"]:
        lines.append("Not owned (anything needing these costs extra):")
        lines += [f"- {item}" for item in kit["not_owned"]]
    return "\n".join(lines)


def score_with_claude(
    posts: list[Post],
    prompt_path: str,
    raw_output_path: str | None = None,
    rubric_path: str | None = None,
    kit_path: str | None = None,
) -> list[dict]:
    """Ask Claude Code to score posts and return the selected entries.

    The raw reply is written to raw_output_path (when given) before parsing,
    so a bad or surprising reply can be inspected after the run.
    """
    if not posts:
        return []

    prompt = Path(prompt_path).read_text(encoding="utf-8")
    if rubric_path:
        prompt = f"{prompt}\n\n{rubric_block(load_rubric(rubric_path))}"
    if kit_path:
        prompt = f"{prompt}\n\n{kit_block(load_kit(kit_path))}"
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
        if raw_output_path:
            Path(raw_output_path).parent.mkdir(parents=True, exist_ok=True)
            Path(raw_output_path).write_text(process.stdout, encoding="utf-8")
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

    if not isinstance(parsed, dict) or not isinstance(parsed.get("entries"), list):
        found = sorted(parsed) if isinstance(parsed, dict) else type(parsed).__name__
        raise RuntimeError(
            f'Model reply has no "entries" list (found: {found})'
        )
    return parsed["entries"]
