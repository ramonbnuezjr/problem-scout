import subprocess

import pytest

from scout import researcher
from scout.fetch import Post


POST = Post("Help", "Help me", "r/test", "https://example.com/a", "Mina", "")


@pytest.fixture
def prompt_file(tmp_path):
    path = tmp_path / "prompt.md"
    path.write_text("Score these.", encoding="utf-8")
    return str(path)


@pytest.fixture
def fake_claude(monkeypatch):
    monkeypatch.setattr(researcher.shutil, "which", lambda name: "/bin/claude")


def test_claude_failure_reports_real_error(monkeypatch, prompt_file, fake_claude):
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args, 1, stdout="", stderr="Not logged in")

    monkeypatch.setattr(researcher.subprocess, "run", fake_run)

    with pytest.raises(RuntimeError, match="Not logged in"):
        researcher.score_with_claude([POST], prompt_file)


def test_claude_timeout_is_reported_as_timeout(monkeypatch, prompt_file, fake_claude):
    def fake_run(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="claude", timeout=kwargs["timeout"])

    monkeypatch.setattr(researcher.subprocess, "run", fake_run)

    with pytest.raises(RuntimeError, match="timed out"):
        researcher.score_with_claude([POST], prompt_file)


def test_claude_timeout_allows_large_batches(monkeypatch, prompt_file, fake_claude):
    seen = {}

    def fake_run(*args, **kwargs):
        seen["timeout"] = kwargs["timeout"]
        return subprocess.CompletedProcess(args, 0, stdout='{"entries": []}', stderr="")

    monkeypatch.setattr(researcher.subprocess, "run", fake_run)

    assert researcher.score_with_claude([POST], prompt_file) == []
    assert seen["timeout"] >= 300
