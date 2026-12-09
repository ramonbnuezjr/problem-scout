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
