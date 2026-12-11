from scout import fetch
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


class FakeFeed:
    def __init__(self, entries, status=200):
        self.entries = entries
        self.status = status

    def get(self, key, default=None):
        return getattr(self, key, default)


class FakeEntry:
    def __init__(self, title, link):
        self.title = title
        self.summary = ""
        self.author = "Mina"
        self.published = ""
        self.link = link


def test_rss_fetch_sends_descriptive_user_agent(monkeypatch):
    seen_agents = []

    def fake_parse(url, agent=None):
        seen_agents.append(agent)
        return FakeFeed([FakeEntry("Help", "https://example.com/a")])

    monkeypatch.setattr(fetch.feedparser, "parse", fake_parse)
    sources = {"reddit_rss": [{"name": "r/test", "url": "https://x"}]}

    posts = fetch.fetch_rss_feeds(sources)

    assert len(posts) == 1
    assert seen_agents == [fetch.USER_AGENT]
    assert "problem-scout" in fetch.USER_AGENT


def test_rss_fetch_warns_when_feed_is_blocked(monkeypatch, caplog):
    monkeypatch.setattr(
        fetch.feedparser, "parse", lambda url, agent=None: FakeFeed([], status=429)
    )
    sources = {"reddit_rss": [{"name": "r/test", "url": "https://x"}]}

    with caplog.at_level("WARNING"):
        assert fetch.fetch_rss_feeds(sources) == []

    assert "r/test" in caplog.text
    assert "429" in caplog.text


def test_empty_sources_lists_configured_feeds_with_no_posts():
    sources = {
        "reddit_rss": [{"name": "r/quiet", "url": "u1"}],
        "raspberry_pi_forum": [{"name": "Pi Forum", "url": "u2"}],
        "wildcard": [],
        "hn_ask": {"enabled": True},
    }
    posts = [Post("t", "t", "Pi Forum", "https://example.com/p", "Mina", "")]

    assert fetch.empty_sources(sources, posts) == [
        "r/quiet",
        "Hacker News Ask HN",
    ]
