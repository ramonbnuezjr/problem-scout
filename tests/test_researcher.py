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


def ok_run(stdout):
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args, 0, stdout=stdout, stderr="")

    return fake_run


def test_reply_without_entries_field_is_an_error_not_an_empty_list():
    with pytest.raises(RuntimeError, match="entries"):
        researcher.parse_model_json('{"picks": [{"title": "x"}]}')


def test_reply_with_entries_is_parsed():
    assert researcher.parse_model_json('{"entries": [{"title": "x"}]}') == [
        {"title": "x"}
    ]
    assert researcher.parse_model_json('{"entries": []}') == []


def test_prompt_names_the_entries_field():
    prompt = open("prompts/researcher.md", encoding="utf-8").read()
    assert '"entries"' in prompt


def test_raw_reply_is_saved_even_when_parsing_fails(
    monkeypatch, prompt_file, fake_claude, tmp_path
):
    monkeypatch.setattr(researcher.subprocess, "run", ok_run('{"picks": []}'))
    raw_path = tmp_path / "data" / "last_model_output.txt"

    with pytest.raises(RuntimeError):
        researcher.score_with_claude([POST], prompt_file, raw_output_path=str(raw_path))

    assert raw_path.read_text(encoding="utf-8") == '{"picks": []}'


RUBRIC_YAML = """scores:
  - name: Real
    question: Is a named person stuck on this right now?
  - name: Interest
    question: Does it touch robotics or quantum computing?
"""


def test_load_rubric_reads_names_and_questions(tmp_path):
    path = tmp_path / "rubric.yaml"
    path.write_text(RUBRIC_YAML, encoding="utf-8")

    rubric = researcher.load_rubric(str(path))

    assert [item["name"] for item in rubric] == ["Real", "Interest"]
    assert rubric[1]["question"] == "Does it touch robotics or quantum computing?"


def test_load_rubric_rejects_item_without_question(tmp_path):
    path = tmp_path / "rubric.yaml"
    path.write_text("scores:\n  - name: Real\n", encoding="utf-8")

    with pytest.raises(ValueError, match="question"):
        researcher.load_rubric(str(path))


def test_full_rubric_questions_reach_the_model(
    monkeypatch, prompt_file, fake_claude, tmp_path
):
    rubric_path = tmp_path / "rubric.yaml"
    rubric_path.write_text(RUBRIC_YAML, encoding="utf-8")
    sent = {}

    def fake_run(args, **kwargs):
        sent["prompt"] = args[2]
        return subprocess.CompletedProcess(args, 0, stdout='{"entries": []}', stderr="")

    monkeypatch.setattr(researcher.subprocess, "run", fake_run)

    researcher.score_with_claude([POST], prompt_file, rubric_path=str(rubric_path))

    assert "- Real: Is a named person stuck on this right now?" in sent["prompt"]
    assert "- Interest: Does it touch robotics or quantum computing?" in sent["prompt"]


def test_project_rubric_has_interest_question():
    rubric = researcher.load_rubric("config/rubric.yaml")
    interest = next(item for item in rubric if item["name"] == "Interest")
    for area in ("quantum computing", "blockchain", "robotics", "home", "cybersecurity"):
        assert area in interest["question"].lower()


KIT_YAML = """owned:
  - Raspberry Pi 5
  - PIR motion sensor
not_owned:
  - soldering iron
"""


def test_kit_list_reaches_the_model(monkeypatch, prompt_file, fake_claude, tmp_path):
    kit_path = tmp_path / "kit.yaml"
    kit_path.write_text(KIT_YAML, encoding="utf-8")
    sent = {}

    def fake_run(args, **kwargs):
        sent["prompt"] = args[2]
        return subprocess.CompletedProcess(args, 0, stdout='{"entries": []}', stderr="")

    monkeypatch.setattr(researcher.subprocess, "run", fake_run)

    researcher.score_with_claude([POST], prompt_file, kit_path=str(kit_path))

    assert "- PIR motion sensor" in sent["prompt"]
    assert "Not owned" in sent["prompt"]
    assert "- soldering iron" in sent["prompt"]


def test_load_kit_requires_owned_list(tmp_path):
    path = tmp_path / "kit.yaml"
    path.write_text("not_owned:\n  - drone\n", encoding="utf-8")

    with pytest.raises(ValueError, match="owned"):
        researcher.load_kit(str(path))


def test_kit_question_uses_fifty_dollar_limit():
    rubric = researcher.load_rubric("config/rubric.yaml")
    kit = next(item for item in rubric if item["name"] == "Kit")
    assert "$50" in kit["question"]
    assert "kit list" in kit["question"].lower()


def test_prompt_asks_for_summary_and_cost():
    prompt = open("prompts/researcher.md", encoding="utf-8").read()
    assert "- asked:" in prompt
    assert "- cost:" in prompt


def test_kit_question_counts_only_the_owners_hardware():
    rubric = researcher.load_rubric("config/rubric.yaml")
    kit = next(item for item in rubric if item["name"] == "Kit")["question"].lower()
    assert "not the asker" in kit


def test_prompt_does_not_guess_pronouns():
    prompt = open("prompts/researcher.md", encoding="utf-8").read().lower()
    assert "do not guess pronouns" in prompt
