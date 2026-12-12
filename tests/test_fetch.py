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


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise fetch.requests.HTTPError(f"HTTP {self.status_code}")


SE_ITEM = {
    "title": "Pump won&#39;t stop &amp; floods tray",
    "body": "<p>How do I stop the <code>relay</code> sticking?</p>",
    "link": "https://raspberrypi.stackexchange.com/questions/1",
    "owner": {"display_name": "Mina"},
    "creation_date": 1765400000,
}


def test_stack_exchange_questions_become_clean_posts(monkeypatch):
    calls = []

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append((url, params, headers))
        return FakeResponse({"items": [SE_ITEM]})

    monkeypatch.setattr(fetch.requests, "get", fake_get)
    sources = {"stack_exchange": [{"name": "SE Pi", "site": "raspberrypi"}]}

    [post] = fetch.fetch_stack_exchange(sources)

    assert post.title == "Pump won't stop & floods tray"
    assert post.text == (
        "Pump won't stop & floods tray\nHow do I stop the relay sticking?"
    )
    assert post.source == "SE Pi"
    assert post.person == "Mina"
    assert post.link == SE_ITEM["link"]
    assert post.published.startswith("2025-12-10")
    url, params, headers = calls[0]
    assert url.startswith("https://api.stackexchange.com/")
    assert params["site"] == "raspberrypi"
    assert params["filter"] == "withbody"
    assert headers == {"User-Agent": fetch.USER_AGENT}


def test_stack_exchange_failure_skips_site_and_warns(monkeypatch, caplog):
    def fake_get(url, params=None, headers=None, timeout=None):
        if params["site"] == "electronics":
            return FakeResponse({"error_message": "throttled"}, status_code=400)
        return FakeResponse({"items": [SE_ITEM]})

    monkeypatch.setattr(fetch.requests, "get", fake_get)
    sources = {
        "stack_exchange": [
            {"name": "SE EE", "site": "electronics"},
            {"name": "SE Pi", "site": "raspberrypi"},
        ]
    }

    with caplog.at_level("WARNING"):
        posts = fetch.fetch_stack_exchange(sources)

    assert [post.source for post in posts] == ["SE Pi"]
    assert "SE EE" in caplog.text


def test_empty_sources_includes_stack_exchange_sites():
    sources = {
        "stack_exchange": [{"name": "SE Pi", "site": "raspberrypi"}],
        "hn_ask": {"enabled": False},
    }

    assert fetch.empty_sources(sources, []) == ["SE Pi"]


def test_hn_outage_returns_no_posts_and_warns(monkeypatch, caplog):
    monkeypatch.setattr(
        fetch.requests,
        "get",
        lambda *args, **kwargs: FakeResponse({}, status_code=503),
    )

    with caplog.at_level("WARNING"):
        assert fetch.fetch_hn_ask() == []

    assert "Hacker News" in caplog.text


def test_hn_connection_error_returns_no_posts(monkeypatch):
    def refuse(*args, **kwargs):
        raise fetch.requests.ConnectionError("network down")

    monkeypatch.setattr(fetch.requests, "get", refuse)

    assert fetch.fetch_hn_ask() == []
