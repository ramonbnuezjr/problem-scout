from scout.fetch import Post
from scout.main import dedupe_against_history, run_status, similarity_to_history
from scout.memory import Memory


HISTORY = Post(
    "Greenhouse sensor alert",
    "Greenhouse sensor alert\nText me when the greenhouse temperature drops at night",
    "SE Pi",
    "https://example.com/old",
    "Mina",
    "",
)


def make_post(title, body, link):
    return Post(title, f"{title}\n{body}", "SE Pi", link, "Sam", "")


def history_posts():
    return [
        HISTORY,
        make_post(
            "Pi 5 camera not detected",
            "I have a Pi 5 and the camera is not detected. I tried a new cable "
            "and the problem is still there. How do I fix this on the Pi?",
            "https://example.com/camera",
        ),
        make_post(
            "Relay clicks but the pump does not run",
            "I have a relay on the Pi and the pump does not run when I switch "
            "it. Is there a way to test if the problem is the relay or the pump?",
            "https://example.com/pump",
        ),
    ]


NEW_PROBLEM = make_post(
    "VL53L0X gives random readings on a Pi Zero",
    "I have a VL53L0X distance sensor on a Pi Zero and the readings are "
    "random. How do I debug this? Is there a way to tell if the problem is "
    "the wiring or the sensor?",
    "https://example.com/new",
)


def test_new_problem_survives_dedupe_against_real_history(tmp_path):
    memory = Memory(str(tmp_path / "scout.db"))
    memory.save_posts(history_posts())

    assert dedupe_against_history([NEW_PROBLEM], memory) == [NEW_PROBLEM]


def test_near_copy_of_history_is_dropped(tmp_path):
    memory = Memory(str(tmp_path / "scout.db"))
    memory.save_posts([HISTORY])
    repost = Post(
        HISTORY.title,
        HISTORY.text + " please",
        "Hacker News",
        "https://example.com/repost",
        "Sam",
        "",
    )

    assert dedupe_against_history([repost], memory) == []


def test_similarity_is_a_fraction_between_zero_and_one():
    corpus = [f"{HISTORY.title} {HISTORY.text}"]

    assert similarity_to_history("anything", []) == 0.0
    assert similarity_to_history(corpus[0], corpus) == 1.0
    unrelated = similarity_to_history("quadcopter motor vibration", corpus)
    assert 0.0 <= unrelated < 0.45


def test_run_status_flags_silent_sources_and_total_dedupe():
    assert run_status([], fresh=10, candidates=4) == "ok"
    assert run_status(["r/x"], fresh=10, candidates=4) == "warn: no posts from r/x"
    assert run_status([], fresh=0, candidates=0) == "ok"
    assert run_status([], fresh=56, candidates=0) == (
        "warn: all 56 fresh posts dropped as duplicates"
    )
    assert run_status(["r/x"], fresh=5, candidates=0) == (
        "warn: no posts from r/x; all 5 fresh posts dropped as duplicates"
    )


def test_only_posts_sent_to_the_model_are_marked_seen(tmp_path, monkeypatch):
    from scout import main

    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "sources.yaml").write_text("hn_ask:\n  enabled: false\n")
    (tmp_path / "config" / "rubric.yaml").write_text(
        "scores:\n  - name: Real\n    question: Is someone stuck?\n"
    )
    (tmp_path / "config" / "kit.example.yaml").write_text("owned:\n  - Pi 5\n")
    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts" / "researcher.md").write_text("Score.")
    posts = [
        make_post(
            f"Question {n}",
            f"How do I fix widget{n} gadget{n} thing{n}?",
            f"https://example.com/{n}",
        )
        for n in range(main.MAX_CANDIDATES + 5)
    ]
    sent = []

    def fake_score(batch, prompt_path, raw_output_path=None, rubric_path=None, kit_path=None):
        sent.extend(batch)
        return []

    monkeypatch.setattr(main, "fetch_all", lambda path: posts)
    monkeypatch.setattr(main, "score_with_claude", fake_score)

    main.run_daily(str(tmp_path))

    memory = Memory(str(tmp_path / "data" / "scout.db"))
    assert len(sent) == main.MAX_CANDIDATES
    assert all(memory.contains_link(post.link) for post in sent)
    assert not any(memory.contains_link(post.link) for post in posts[len(sent):])


def test_take_turns_gives_each_source_a_fair_share():
    from scout.main import take_turns

    def batch(source, count):
        return [
            Post(f"{source} {n}", "", source, f"https://x/{source}/{n}", "Sam", "")
            for n in range(count)
        ]

    pi, ee, robotics = batch("Pi", 16), batch("EE", 13), batch("Robotics", 27)

    ordered = take_turns(pi + ee + robotics)

    assert [post.source for post in ordered[:6]] == [
        "Pi", "EE", "Robotics", "Pi", "EE", "Robotics",
    ]
    assert sorted(ordered, key=id) == sorted(pi + ee + robotics, key=id)
    assert [post for post in ordered if post.source == "Pi"] == pi
    first_30 = [post.source for post in ordered[:30]]
    assert first_30.count("Robotics") == 10


def test_kit_path_prefers_private_file_over_example(tmp_path):
    from scout.main import kit_path

    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "kit.example.yaml").write_text("owned: [a]\n")
    assert kit_path(str(tmp_path)).endswith("kit.example.yaml")

    (tmp_path / "config" / "kit.yaml").write_text("owned: [b]\n")
    assert kit_path(str(tmp_path)).endswith("config/kit.yaml")
