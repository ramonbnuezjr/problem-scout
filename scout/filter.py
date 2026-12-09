from __future__ import annotations

import re

from scout.fetch import Post


PROBLEM_PATTERNS = (
    r"\bi wish\b",
    r"\bis there (?:a|any) way\b",
    r"\bhow (?:do|can) i\b",
    r"\bneed help\b",
    r"\blooking for\b",
    r"\bautomate\b",
    r"\bproblem\b",
    r"\bstruggle\b",
    r"\bsensor\b",
    r"\bnotification\b",
    r"\balarm\b",
)


def is_problem_shaped(post: Post) -> bool:
    text = f"{post.title} {post.text}".lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return any(re.search(pattern, text) for pattern in PROBLEM_PATTERNS)


def keyword_filter(posts: list[Post]) -> list[Post]:
    return [post for post in posts if is_problem_shaped(post)]
