import pytest

from app.guards import extract, scan


@pytest.mark.parametrize("op,modern", [("<", False), (">=", True)])
def test_coverage(op, modern):
    (guard,) = extract(f"if Database.sqlite_version_info {op} (3,35,5): pass", "a.py")
    assert guard.modern is modern
    assert not guard.obsolete((3, 35))
    assert guard.obsolete((3, 35, 5))
    assert guard.obsolete((3, 37))


def test_nonliteral_fails_closed():
    with pytest.raises(ValueError):
        list(extract("sqlite3.sqlite_version_info < THRESHOLD", "a.py"))


def test_no_target_imports(tmp_path):
    backend = tmp_path / "django/db/backends/sqlite3"
    backend.mkdir(parents=True)
    (backend / "features.py").write_text(
        "raise RuntimeError()\nclass DatabaseFeatures:\n minimum_database_version = (3, 37)\n feature = Database.sqlite_version_info >= (3, 37, 0)"
    )
    floor, rules = scan(tmp_path)
    assert len(rules) == 1 and rules[0].obsolete(floor)
