from __future__ import annotations

import argparse
import os
from itertools import zip_longest
import logging
import sys

from scout.fetch import Post, empty_sources, fetch_all, load_sources
from scout.filter import keyword_filter
from scout.memory import Memory
from scout.report import write_digest
from scout.researcher import load_rubric, score_with_claude
from scout.retrieval import search


# Most posts sent to the model per run; keeps each call small and cheap.
MAX_CANDIDATES = 30

# Fraction of an exact copy's score at which a post counts as a repeat.
# On 2026-12-10, real new questions scored 0.13-0.22; a near-copy scored 0.99.
DEDUP_THRESHOLD = 0.45


def similarity_to_history(text: str, corpus: list[str]) -> float:
    """Score how closely text matches past posts, from 0.0 (new) to 1.0 (copy).

    search() returns raw BM25 points, which have no upper limit. Dividing the
    best match by the score the text earns against itself turns those points
    into a fraction, so a fixed threshold means the same thing as history grows.
    """
    if not corpus:
        return 0.0
    if text in corpus:
        return 1.0
    results = search(corpus + [text], text, k=len(corpus) + 1)
    self_score = next((r["score"] for r in results if r["text"] == text), 0.0)
    others = [r["score"] for r in results if r["text"] != text]
    if self_score <= 0 or not others:
        return 0.0
    return min(max(others) / self_score, 1.0)


def dedupe_against_history(
    posts: list[Post], memory: Memory, threshold: float = DEDUP_THRESHOLD
) -> list[Post]:
    """Keep only posts that are not about a problem already in history."""
    corpus = memory.list_corpus()
    return [
        post
        for post in posts
        if similarity_to_history(f"{post.title} {post.text}", corpus) < threshold
    ]


def take_turns(posts: list[Post]) -> list[Post]:
    """Reorder posts so each source takes a turn: A1, B1, C1, A2, B2, ...

    Without this, the per-run cap would fill up with whichever source was
    fetched first. Order within each source is kept.
    """
    groups: dict[str, list[Post]] = {}
    for post in posts:
        groups.setdefault(post.source, []).append(post)
    return [
        post
        for round_ in zip_longest(*groups.values())
        for post in round_
        if post is not None
    ]


def run_status(silent: list[str], fresh: int, candidates: int) -> str:
    """Summarize a run as "ok" or a warning naming what went quietly wrong."""
    warnings = []
    if silent:
        warnings.append(f"no posts from {', '.join(silent)}")
    if fresh and not candidates:
        warnings.append(f"all {fresh} fresh posts dropped as duplicates")
    return f"warn: {'; '.join(warnings)}" if warnings else "ok"


def kit_path(root: str) -> str:
    """Return the private kit list if present, else the committed example."""
    private = f"{root}/config/kit.yaml"
    if os.path.exists(private):
        return private
    logging.getLogger(__name__).warning(
        "config/kit.yaml not found; scoring Kit against kit.example.yaml"
    )
    return f"{root}/config/kit.example.yaml"


def run_daily(root: str = ".") -> str:
    sources = f"{root}/config/sources.yaml"
    prompt = f"{root}/prompts/researcher.md"
    db = f"{root}/data/scout.db"
    raw_output = f"{root}/data/last_model_output.txt"
    rubric_path = f"{root}/config/rubric.yaml"

    posts = fetch_all(sources)
    silent = empty_sources(load_sources(sources), posts)
    filtered = keyword_filter(posts)
    memory = Memory(db)
    fresh = [post for post in filtered if not memory.contains_link(post.link)]
    candidates = dedupe_against_history(fresh, memory)
    status = run_status(silent, len(fresh), len(candidates))
    if status != "ok":
        print(f"WARNING: {status.removeprefix('warn: ')}", file=sys.stderr)

    try:
        # Only posts the model actually judged are marked seen; the rest stay
        # eligible for the next run.
        scored = take_turns(candidates)[:MAX_CANDIDATES]
        entries = score_with_claude(
            scored,
            prompt,
            raw_output_path=raw_output,
            rubric_path=rubric_path,
            kit_path=kit_path(root),
        )
        entries = entries[:5]
        names = [item["name"] for item in load_rubric(rubric_path)]
        digest = write_digest(entries, f"{root}/reports", score_names=names)
        memory.save_posts(scored)
        memory.record_run(len(candidates), str(digest), status)
        return str(digest)
    except Exception as error:
        memory.record_run(len(candidates), "", f"error: {error}")
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Problem Scout researcher")
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    print(run_daily(args.root))


if __name__ == "__main__":
    main()
