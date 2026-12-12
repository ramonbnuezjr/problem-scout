from __future__ import annotations

import html
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

import feedparser
import requests
import yaml


logger = logging.getLogger(__name__)

# Reddit asks automated clients to identify themselves as
# platform:app-name:version. Anonymous requests are often refused with HTTP 429.
USER_AGENT = "macos:problem-scout:0.1 (personal daily RSS digest)"
RSS_SECTIONS = ("reddit_rss", "raspberry_pi_forum", "wildcard")
HN_ASK_SOURCE = "Hacker News Ask HN"
STACK_EXCHANGE_URL = "https://api.stackexchange.com/2.3/questions"
HTML_TAG = re.compile(r"<[^>]+>")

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
    for section in RSS_SECTIONS:
        for feed in sources.get(section, []) or []:
            parsed = feedparser.parse(feed["url"], agent=USER_AGENT)
            if not parsed.entries:
                logger.warning(
                    "Feed %s returned no posts (HTTP status %s)",
                    feed["name"],
                    parsed.get("status", "unknown"),
                )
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
    try:
        response = requests.get(
            url,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=20,
        )
        response.raise_for_status()
        hits = response.json().get("hits", [])
    except (requests.RequestException, ValueError) as error:
        # An outage costs this one source, not the whole run; the run's
        # status will list it as silent.
        logger.warning("Hacker News Ask HN failed: %s", error)
        return []
    posts: list[Post] = []
    for hit in hits:
        title = (hit.get("title") or "").strip()
        text = (hit.get("story_text") or hit.get("comment_text") or "").strip()
        if not title:
            continue
        posts.append(
            Post(
                title,
                f"{title}\n{text}",
                HN_ASK_SOURCE,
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


def html_to_text(markup: str) -> str:
    """Strip HTML tags and decode entities such as &amp; into plain text."""
    without_tags = HTML_TAG.sub(" ", markup)
    return " ".join(html.unescape(without_tags).split())


def fetch_stack_exchange(sources: dict, limit: int = 50) -> list[Post]:
    """Fetch the newest questions from each configured Stack Exchange site.

    A site that fails is logged and skipped so one outage cannot stop the run.
    """
    posts: list[Post] = []
    for site in sources.get("stack_exchange", []) or []:
        params = {
            "site": site["site"],
            "order": "desc",
            "sort": "creation",
            "pagesize": limit,
            "filter": "withbody",
        }
        try:
            response = requests.get(
                STACK_EXCHANGE_URL,
                params=params,
                headers={"User-Agent": USER_AGENT},
                timeout=20,
            )
            response.raise_for_status()
            items = response.json().get("items", [])
        except (requests.RequestException, ValueError) as error:
            logger.warning("Stack Exchange %s failed: %s", site["name"], error)
            continue
        for item in items:
            title = html_to_text(item.get("title", ""))
            body = html_to_text(item.get("body", ""))
            owner = item.get("owner", {}).get("display_name", "")
            created = datetime.fromtimestamp(
                item.get("creation_date", 0), tz=timezone.utc
            )
            posts.append(
                Post(
                    title,
                    f"{title}\n{body}",
                    site["name"],
                    item.get("link", ""),
                    html.unescape(owner) or "unnamed poster",
                    created.isoformat(),
                )
            )
    return posts


def fetch_all(sources_path: str) -> list[Post]:
    sources = load_sources(sources_path)
    posts = fetch_rss_feeds(sources)
    posts.extend(fetch_stack_exchange(sources))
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


def empty_sources(sources: dict, posts: Iterable[Post]) -> list[str]:
    """Return configured source names that produced no posts this run."""
    names = [
        feed["name"]
        for section in RSS_SECTIONS
        for feed in sources.get(section, []) or []
    ]
    names += [site["name"] for site in sources.get("stack_exchange", []) or []]
    if sources.get("hn_ask", {}).get("enabled", True):
        names.append(HN_ASK_SOURCE)
    found = {post.source for post in posts}
    return [name for name in names if name not in found]
