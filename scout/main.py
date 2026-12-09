from __future__ import annotations

import argparse

from scout.fetch import fetch_all
from scout.filter import keyword_filter
from scout.memory import Memory
from scout.report import write_digest
from scout.researcher import score_with_claude
from scout.retrieval import search


DEDUP_THRESHOLD = 0.45


def dedupe_against_history(posts, memory: Memory, threshold: float = DEDUP_THRESHOLD):
    corpus = memory.list_corpus()
    unique = []
    for post in posts:
        matches = search(corpus, f"{post.title} {post.text}", k=3)
        if not matches or matches[0]["score"] < threshold:
            unique.append(post)
    return unique


def run_daily(root: str = ".") -> str:
    sources = f"{root}/config/sources.yaml"
    prompt = f"{root}/prompts/researcher.md"
    db = f"{root}/data/scout.db"

    posts = fetch_all(sources)
    filtered = keyword_filter(posts)
    memory = Memory(db)
    fresh = [post for post in filtered if not memory.contains_link(post.link)]
    candidates = dedupe_against_history(fresh, memory)

    try:
        entries = score_with_claude(candidates[:30], prompt)
        entries = entries[:5]
        digest = write_digest(entries, f"{root}/reports")
        memory.save_posts(candidates)
        memory.record_run(len(candidates), str(digest), "ok")
        return str(digest)
    except Exception as error:
        memory.record_run(len(candidates), "", f"error: {error}")
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Problem Scout researcher")
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    print(run_daily(args.root))


if __name__ == "__main__":
    main()
