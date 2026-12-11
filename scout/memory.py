from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    link TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    text TEXT NOT NULL,
    person TEXT NOT NULL,
    published TEXT,
    seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    score_total INTEGER,
    scored_at TEXT
);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    ran_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    candidates INTEGER NOT NULL,
    digest TEXT NOT NULL,
    status TEXT NOT NULL
);
"""


def local_timestamp() -> str:
    """Return the current local time with its UTC offset, e.g. ...T19:11-05:00."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


class Memory:
    def __init__(self, db_path: str = "data/scout.db"):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        with self.connection() as connection:
            connection.executescript(SCHEMA)

    @contextmanager
    def connection(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def contains_link(self, link: str) -> bool:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT 1 FROM posts WHERE link = ?",
                (link,),
            ).fetchone()
            return row is not None

    def save_posts(self, posts) -> int:
        saved = 0
        with self.connection() as connection:
            for post in posts:
                cursor = connection.execute(
                    "INSERT OR IGNORE INTO posts "
                    "(source, link, title, text, person, published, seen_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        post.source,
                        post.link,
                        post.title,
                        post.text,
                        post.person,
                        post.published,
                        local_timestamp(),
                    ),
                )
                saved += cursor.rowcount
        return saved

    def list_corpus(self) -> list[str]:
        with self.connection() as connection:
            rows = connection.execute(
                "SELECT title || ' ' || text FROM posts"
            ).fetchall()
            return [row[0] for row in rows]

    def record_run(self, candidates: int, digest: str, status: str) -> None:
        with self.connection() as connection:
            connection.execute(
                "INSERT INTO runs(ran_at, candidates, digest, status) "
                "VALUES (?, ?, ?, ?)",
                (local_timestamp(), candidates, digest, status),
            )
