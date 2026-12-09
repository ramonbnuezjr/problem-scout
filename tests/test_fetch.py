from scout.fetch import Post, deduplicate_posts


def test_deduplicate_posts_uses_source_and_link():
    first = Post(
        "Sensor alert",
        "Send an alert",
        "Gardening",
        "https://example.com/one",
        "Mina",
        "",
    )
    duplicate = Post(
        "Different title",
        "Same link",
        "gardening",
        "https://example.com/one",
        "Mina",
        "",
    )
    other = Post(
        "Sensor alert",
        "Send an alert",
        "Robotics",
        "https://example.com/one",
        "Sam",
        "",
    )

    result = deduplicate_posts([first, duplicate, other])

    assert result == [first, other]
