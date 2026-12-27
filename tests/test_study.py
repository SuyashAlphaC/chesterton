import json
from pathlib import Path

from app.guards import extract
from research.history import SOURCES
from research.replay import CURRENT, PRIOR, SUITES

EVIDENCE = Path(__file__).resolve().parents[1] / "web/src/evidence"


def test_provenance_and_replay_coverage():
    history = json.loads((EVIDENCE / "history.json").read_text())
    cases = json.loads((EVIDENCE / "replay.json").read_text())
    assert {(h["commit"], h["pull"]) for h in history} == set(SOURCES)
    assert len(cases) == len(SUITES)
    assert {tuple(r["threshold"]) for r in cases} == set(SUITES)
    for case in cases:
        (guard,) = extract(case["expression"], case["path"])
        assert guard.modern == case["modern"]
        assert tuple(case["threshold"]) == guard.threshold
        assert case["suite"] == SUITES[guard.threshold]
        links = [
            c["kind"]
            for h in history
            for c in h["changes"]
            if c["expression"] == case["expression"] and c["path"] == case["path"]
        ]
        historical = case["revision"] == PRIOR
        assert links == (["added", "removed"] if historical else ["added"])
        assert case["revision"] in (PRIOR, CURRENT)
        assert not guard.obsolete(tuple(case["floor"]))
        assert guard.obsolete((3, 37)) == historical
        engines = {row["engine"]: row for row in case["runs"]}
        assert set(engines) == (
            {"3.31.1", "3.37.2", "3.47.2"} if historical else {"3.37.2", "3.47.2"}
        )
        for engine, row in engines.items():
            base, removed = row["baseline"], row["removal"]
            assert base["tests"] > 0 and not base["failures"]
            below = tuple(map(int, engine.split("."))) < guard.threshold
            assert bool(removed["failures"]) == below
            if not below:
                assert base == removed and base["tests"] > base["skipped"]
