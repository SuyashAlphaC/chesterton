from collections import Counter

import pytest

from app.benchmark import benchmark
from app.discovery import catalog
from app.evidence import replay
from app.offline import analyze, export_sample
from app.sample import CHANGE, batch

RULES = catalog()


def score(key):
    rule = RULES[key]
    return replay(rule, *batch(rule), CHANGE)


def test_sources_and_outcomes():
    assert Counter(r["source"] for r in RULES.values()) == {
        "Ticket": 5,
        "Code": 5,
        "Chat": 5,
        "Override": 5,
    }
    reports = [score(key)[0] for key in RULES]
    assert Counter(r["status"] for r in reports) == {
        "Candidate": 5,
        "Keep": 9,
        "Blocked": 2,
        "Inconclusive": 4,
    }
    assert [r["id"] for r in reports if r["status"] == "Candidate"] == [
        f"AP-00{i}" for i in range(1, 6)
    ]


def test_paid_filter_is_misleading():
    metrics = benchmark([17])["results"]
    assert [x["fp"] for x in metrics.values()] == [15, 6, 0]
    r, t = score("AP-006")
    assert r["hits"] == 26 and r["paid_hits"] == 0 and r["unsafe"] == 25
    assert all(row["before"] == "Review" for row in t)


def test_unrelated_harm_and_mandatory_reviews():
    r, t = score("AP-020")
    assert r["hits"] == 0 and r["unsafe"] == 2 and r["status"] == "Blocked"
    assert all(
        not x["unsafe"] and x["after"] == "Review" for x in t if x["mandatory_review"]
    )
    assert sum(x["after"] == "Approve" for x in t) == r["changed"]


@pytest.mark.parametrize(
    "key,reason",
    [
        ("AP-015", "Too few"),
        ("AP-016", "ledger"),
        ("AP-017", "positive control"),
        ("AP-018", "outcome"),
    ],
)
def test_data_gaps(key, reason):
    r, _ = score(key)
    assert r["status"] == "Inconclusive" and reason in r["why"]


def test_zero_event_threshold_and_scope():
    rule = RULES["AP-001"]
    rows, expected = batch(rule)
    post = [x for x in rows if x["day"] >= CHANGE.isoformat()]
    for n, status in [(298, "Inconclusive"), (299, "Candidate")]:
        for i, x in enumerate(post):
            x["mandatory_review"] = i >= n
        r, _ = replay(rule, rows, expected, CHANGE)
        assert r["status"] == status and r["changed"] == n


def test_repeat_crossing_change_and_suppressed_by_another_control():
    rule = RULES["AP-001"]
    rows, expected = batch(rule)
    rows[0]["number"] = "abc"
    rows[-1].update(number=" ABC ", mandatory_review=True)
    r, _ = replay(rule, rows, expected, CHANGE)
    assert r["hits"] == 1 and r["unsafe"] == 0 and r["status"] == "Keep"


def test_import_validation_and_missing_row():
    payload = export_sample("AP-001")
    assert analyze(payload)["status"] == "Candidate"
    rows = payload["invoices"]
    rows.pop()
    assert analyze(payload)["status"] == "Inconclusive"
    for change in [
        {"vendor": "Other"},
        {"id": rows[0]["id"]},
        {"day": "2000-01-01"},
        {"mandatory_review": "false"},
        {"number": " "},
    ]:
        bad = {**payload, "invoices": [*rows[:-1], {**rows[-1], **change}]}
        with pytest.raises(ValueError):
            analyze(bad)


def test_daily_batch_uncertainty_is_conservative_by_default():
    payload = export_sample("AP-002")
    del payload["risk_unit"]
    report = analyze(payload)
    assert report["status"] == "Inconclusive" and report["upper"] > 0.05
    assert report["upper"] == report["day_upper"]
