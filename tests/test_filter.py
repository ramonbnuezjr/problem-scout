from scout.fetch import Post
from scout.filter import is_problem_shaped


def test_problem_shaped_post_matches_request():
    post = Post("I wish", "I wish there was a way to automate greenhouse watering", "test", "https://example.com", "Alex", "")
    assert is_problem_shaped(post)


def test_news_post_is_not_problem_shaped():
    post = Post("New firmware released", "A new firmware package is available", "test", "https://example.com/2", "Team", "")
    assert not is_problem_shaped(post)
