from __future__ import annotations

from datetime import date
from pathlib import Path


def write_digest(
    entries: list[dict],
    report_dir: str = "reports",
    score_names: list[str] | None = None,
) -> Path:
    Path(report_dir).mkdir(parents=True, exist_ok=True)
    path = Path(report_dir) / f"{date.today().isoformat()}.md"

    lines = [f"# Problem Scout — {date.today().isoformat()}", ""]
    if not entries:
        lines.extend(["No strong problems found today.", ""])
    for entry in entries:
        scores = entry.get("scores", {})
        lines.extend([
            f"## {entry.get('title', 'Untitled problem')}",
            f"Source: {entry.get('source', 'unknown')}, {entry.get('link', '')}",
            f"Who has it: {entry.get('person') or entry.get('who') or 'unknown'}",
            f"Build idea: {entry.get('build', 'No build idea returned')}",
            "Scores: " + " · ".join(
                f"{name} {scores.get(name, 0)}" for name in (score_names or list(scores))
            ),
            f"Why it made the cut: {entry.get('why', 'No reason returned')}",
            "",
        ])

    path.write_text("\n".join(lines), encoding="utf-8")
    return path
