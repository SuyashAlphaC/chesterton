"""Execute pinned Django tests twice, changing only one guard in a temporary tree."""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

from app.guards import scan

PRIOR = "0c487aa3a7b2417481bf48c1e5355c855873e210"
CURRENT = "bb4be85f88aa6535bcebf2cf2f7ea5661d8b45b5"
ENGINES = {"v331": "3.31.1", "v337": "3.37.2", "v347": "3.47.2"}
SUITES = {
    (
        3,
        35,
        5,
    ): "schema.tests.SchemaTests.test_remove_field schema.tests.SchemaTests.test_remove_indexed_field",
    (3, 35): "queries.test_db_returning bulk_create",
    (3, 39): "aggregation",
    (3, 44, 0): "aggregation",
    (
        3,
        47,
    ): "model_fields.test_jsonfield.TestQuerying.test_lookups_special_chars_double_quotes",
}


def snapshot(repo, revision, dest):
    # Use the committed tree, never the caller's working files.
    with tempfile.TemporaryFile() as stream:
        subprocess.run(
            ["git", "-C", repo, "archive", revision], stdout=stream, check=True
        )
        stream.seek(0)
        subprocess.run(["tar", "-x", "-C", dest], stdin=stream, check=True)


def outcome(log, code):
    count = re.search(r"^Ran (\d+) tests? in ", log, re.MULTILINE)
    # SQLite can reject INSERT ... RETURNING while Django creates its test DB.
    startup = 'django.db.utils.OperationalError: near "RETURNING": syntax error'
    if not count and code == 1 and log.rstrip().endswith(startup):
        return {"tests": 0, "skipped": 0, "failures": [startup], "phase": "setup"}
    if (
        not count
        or code not in (0, 1)
        or not re.search(r"^(OK|FAILED)\b", log, re.MULTILINE)
    ):
        raise RuntimeError(log[-1800:])
    skip = re.search(r"skipped=(\d+)", log)
    failures = re.findall(r"^(?:ERROR|FAIL): (\S+)", log, re.MULTILINE)
    if bool(failures) != bool(code):
        raise RuntimeError("Unclassified test result: " + log[-800:])
    return {
        "tests": int(count[1]),
        "skipped": int(skip[1]) if skip else 0,
        "failures": failures,
        "errors": sorted(
            set(
                re.findall(
                    r"^django.db.utils.OperationalError: (.+)$", log, re.MULTILINE
                )
            )
        ),
    }


def run(root, src, db, suite):
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(src),
        "LD_LIBRARY_PATH": str(root / db),
        "PYTHONPATH": str(src),
        "PYTHONDONTWRITEBYTECODE": "1",
        "LC_ALL": "C.UTF-8",
    }

    def python(*args):
        return subprocess.run(
            [root / "py/bin/python", *args],
            cwd=src / "tests",
            check=False,
            env=env,
            timeout=120,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )

    probe = python("-c", "import sqlite3;print(sqlite3.sqlite_version)")
    if probe.returncode or probe.stdout.strip() != ENGINES[db]:
        raise RuntimeError("Wrong SQLite engine: " + probe.stdout)
    result = python("runtests.py", "--parallel=1", "-v", "0", *suite.split())
    return outcome(result.stdout, result.returncode)


def replay(root, checkout, revision, thresholds, databases):
    with tempfile.TemporaryDirectory() as scratch:
        src = Path(scratch)
        snapshot(root / checkout, revision, src)
        floor, guards = scan(src)
        for threshold in thresholds:
            (guard,) = [g for g in guards if g.threshold == threshold]
            suite = SUITES[threshold]
            file = src / guard.path
            original = file.read_text()
            if (
                original.count(guard.expression) != 1
                or original.splitlines()[guard.line - 1].count(guard.expression) != 1
            ):
                raise RuntimeError("Ambiguous mutation site")
            mutated = original.replace(guard.expression, str(guard.modern))
            pairs = []
            for db in databases:
                baseline = run(root, src, db, suite)
                if baseline["failures"]:
                    raise RuntimeError(f"Baseline failure: {baseline}")
                try:
                    file.write_text(mutated)
                    removal = run(root, src, db, suite)
                finally:
                    file.write_text(original)
                pairs.append(
                    {"engine": ENGINES[db], "baseline": baseline, "removal": removal}
                )
            yield {
                "revision": revision,
                "path": guard.path,
                "line": guard.line,
                "expression": guard.expression,
                "modern": guard.modern,
                "threshold": threshold,
                "floor": floor,
                "suite": suite,
                "runs": pairs,
            }


def experiment(root):
    return [
        *replay(root, "prior", PRIOR, [(3, 35, 5), (3, 35)], list(ENGINES)),
        *replay(
            root, "django", CURRENT, [(3, 39), (3, 44, 0), (3, 47)], ["v337", "v347"]
        ),
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(experiment(parser.parse_args().root.resolve()), indent=2))
