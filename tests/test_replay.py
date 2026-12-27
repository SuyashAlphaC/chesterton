import pytest

from research.replay import outcome


def test_no_silent_green():
    for output, code in [
        ("OK", 0),
        ("ImportError", 1),
        ("Ran 3 tests in 0.02s\nFAILED", 1),
    ]:
        with pytest.raises(RuntimeError):
            outcome(output, code)


def test_skips_and_failures_stay_visible():
    parsed = outcome(
        "ERROR: test_abc (abc)\nRan 3 tests in 0.4s\nFAILED (errors=1, skipped=1)", 1
    )
    assert parsed == {"tests": 3, "skipped": 1, "failures": ["test_abc"], "errors": []}


def test_returning_setup_error_is_not_counted_as_a_completed_test():
    result = outcome(
        'django.db.utils.OperationalError: near "RETURNING": syntax error', 1
    )
    assert result["phase"] == "setup" and result["failures"] and not result["tests"]
