from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

import feedparser
import requests
import yaml


@dataclass(frozen=True)
class Post:
    title: str
    text: str
    source: str
    link: str
    person: str
    published: str


def load_sources(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def fetch_rss_feeds(sources: dict) -> list[Post]:
    posts: list[Post] = []
    for section in ("reddit_rss", "raspberry_pi_forum", "wildcard"):
        for feed in sources.get(section, []) or []:
            parsed = feedparser.parse(feed["url"])
            for entry in parsed.entries:
                title = getattr(entry, "title", "").strip()
                summary = getattr(entry, "summary", "").strip()
                person = getattr(entry, "author", "") or "unnamed poster"
                published = getattr(entry, "published", "") or getattr(
                    entry,
                    "updated",
                    "",
                )
                posts.append(
                    Post(
                        title,
                        f"{title}\n{summary}",
                        feed["name"],
                        getattr(entry, "link", ""),
                        person,
                        published,
                    )
                )
    return posts


def fetch_hn_ask(limit: int = 100) -> list[Post]:
    url = "https://hn.algolia.com/api/v1/search_by_date"
    params = {"tags": "ask_hn", "hitsPerPage": limit}
    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    posts: list[Post] = []
    for hit in response.json().get("hits", []):
        title = (hit.get("title") or "").strip()
        text = (hit.get("story_text") or hit.get("comment_text") or "").strip()
        if not title:
            continue
        posts.append(
            Post(
                title,
                f"{title}\n{text}",
                "Hacker News Ask HN",
                hit.get("url")
                or (
                    "https://news.ycombinator.com/item?id="
                    f"{hit.get('objectID')}"
                ),
                hit.get("author") or "anonymous poster",
                hit.get("created_at")
                or datetime.now(timezone.utc).isoformat(),
            )
        )
    return posts


def fetch_all(sources_path: str) -> list[Post]:
    sources = load_sources(sources_path)
    posts = fetch_rss_feeds(sources)
    if sources.get("hn_ask", {}).get("enabled", True):
        posts.extend(fetch_hn_ask())
    return deduplicate_posts(posts)


def deduplicate_posts(posts: Iterable[Post]) -> list[Post]:
    seen: set[tuple[str, str]] = set()
    unique: list[Post] = []
    for post in posts:
        key = (post.source.lower(), post.link.lower())
        if key not in seen:
            seen.add(key)
            unique.append(post)
    return unique
