from scout.report import write_digest


def test_report_writes_markdown(tmp_path):
    entries = [{
        "title": "Soil sensor alert",
        "source": "r/gardening",
        "link": "https://example.com/soil",
        "who": "Mina",
        "build": "Pi + DHT11 + push alert",
        "scores": {"Real": 5, "Fit": 5, "Effort": 4, "Kit": 4, "Story": 3},
        "why": "A specific person has a clear recurring problem.",
    }]

    path = write_digest(entries, str(tmp_path))
    text = path.read_text(encoding="utf-8")
    assert "## Soil sensor alert" in text
    assert "Real 5" in text


def test_report_shows_every_rubric_score_in_rubric_order(tmp_path):
    entries = [{
        "title": "Drone geofence alert",
        "scores": {"Real": 4, "Interest": 5, "Fit": 3},
    }]

    path = write_digest(entries, str(tmp_path), score_names=["Real", "Fit", "Interest"])

    assert "Scores: Real 4 · Fit 3 · Interest 5" in path.read_text(encoding="utf-8")


def test_report_shows_what_they_asked_and_cost(tmp_path):
    entries = [{
        "title": "Dog-bark alert",
        "asked": "Wants a barking sound when someone is at the door.",
        "cost": "$0: uses owned PIR sensor and speaker",
        "scores": {"Kit": 5},
    }]

    text = write_digest(entries, str(tmp_path)).read_text(encoding="utf-8")

    assert "What they asked: Wants a barking sound when someone is at the door." in text
    assert "Extra cost: $0: uses owned PIR sensor and speaker" in text
