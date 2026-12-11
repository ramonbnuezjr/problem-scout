from scout.fetch import Post
from scout.memory import Memory


def test_memory_saves_and_finds_post(tmp_path):
    db = tmp_path / "scout.db"
    memory = Memory(str(db))
    post = Post(
        "Greenhouse sensor",
        "Text me when temperature drops",
        "gardening",
        "https://example.com/one",
        "Mina",
        "",
    )

    assert memory.save_posts([post]) == 1
    assert memory.contains_link(post.link)
    assert memory.save_posts([post]) == 0


def test_memory_lists_saved_corpus_and_records_run(tmp_path):
    db = tmp_path / "scout.db"
    memory = Memory(str(db))
    post = Post(
        "Greenhouse sensor",
        "Text me when temperature drops",
        "gardening",
        "https://example.com/one",
        "Mina",
        "",
    )

    memory.save_posts([post])

    assert memory.list_corpus() == [
        "Greenhouse sensor Text me when temperature drops"
    ]

    memory.record_run(3, "reports/2026-12-09.md", "ok")


def test_run_timestamp_uses_local_time(tmp_path):
    from datetime import datetime

    memory = Memory(str(tmp_path / "scout.db"))
    memory.record_run(1, "reports/x.md", "ok")

    with memory.connection() as connection:
        ran_at = connection.execute("SELECT ran_at FROM runs").fetchone()[0]

    stamp = datetime.fromisoformat(ran_at)
    now = datetime.now().astimezone()
    assert stamp.tzinfo is not None
    assert stamp.utcoffset() == now.utcoffset()
    assert abs((now - stamp).total_seconds()) < 60
