"""Verify reviewed provenance links against Django's public commit and PR records."""

import json
import re
import subprocess

from app.guards import extract

# A commit may belong to a multi-commit PR or have been applied manually.
SOURCES = [
    ("3702819227fd0cdd9b581cd99e11d1561d51cbeb", 15417),
    ("98abc0c90e0eb7fe3a71cfa360962cf59605f1d3", 14227),
    ("b863c5ffde0bafa5eaa9f262103eaeb71877787c", 17468),
    ("4b977a5d7283e7ca51288cc0ed0860e0004653ca", 18361),
    ("47eafd139bf5ffafd41cdde40e6645165c92e297", 18900),
    ("d506e4a52847ed4fb80754175d76b6b83ff90929", 19972),
]


def github(path):
    return json.loads(
        subprocess.check_output(["gh", "api", "repos/django/django/" + path])
    )


def inspect(sha, pr):
    record = github(f"commits/{sha}")
    request = github(f"pulls/{pr}")
    ticket = int(re.search(r"#(\d+)", record["commit"]["message"])[1])
    if f"#{ticket} " not in request["title"] or record["sha"] != sha:
        raise ValueError("Commit and PR ticket mismatch")
    changes = []
    for file in record["files"]:
        if not file["filename"].startswith("django/db/backends/sqlite3/"):
            continue
        for line in file.get("patch", "").splitlines():
            if not line.startswith(("+", "-")):
                continue
            match = re.search(
                r"Database\.sqlite_version_info (?:>=|<) \([0-9, ]+\)", line
            )
            if match:
                (guard,) = extract(match[0], file["filename"])
                changes.append(
                    {
                        "kind": "added" if line[0] == "+" else "removed",
                        "expression": guard.expression,
                        "path": guard.path,
                    }
                )
    if not changes:
        raise ValueError("No direct guard changes in upstream diff")
    return {
        "commit": sha,
        "ticket": ticket,
        "pull": pr,
        "merged": request["merged_at"] is not None,
        "date": record["commit"]["committer"]["date"][:10],
        "changes": changes,
    }


if __name__ == "__main__":
    print(json.dumps([inspect(*s) for s in SOURCES], indent=2))
