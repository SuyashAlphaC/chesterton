# Django compatibility study

Chesterton checked whether five SQLite version branches still protect users. Two cases reconstruct a completed Django change. Three exercise branches still present at the pinned revision. The experiment found no removal to propose upstream.

## Reading the results

Each cell describes the effect of forcing the modern path on that engine. The two earlier rules use [the parent of Django’s removal commit](https://github.com/django/django/tree/0c487aa3a7b2417481bf48c1e5355c855873e210). The other three use [Django at bb4be85f](https://github.com/django/django/tree/bb4be85f88aa6535bcebf2cf2f7ea5661d8b45b5).

| Rule and original ticket | SQLite 3.31.1 | SQLite 3.37.2 | SQLite 3.47.2 | Decision |
|---|---|---|---|---|
| [Drop a column](https://code.djangoproject.com/ticket/32502) | DROP syntax error | Pass | Pass | Retired upstream |
| [Return inserted values](https://code.djangoproject.com/ticket/32501) | Setup fails on RETURNING | Pass | Pass | Retired upstream |
| [Group before HAVING](https://code.djangoproject.com/ticket/34967) | Outside support | Missing GROUP BY error | Pass | Keep |
| [Order inside aggregates](https://code.djangoproject.com/ticket/35444) | Outside support | ORDER syntax errors | Pass | Keep |
| [Skip quoted JSON key test](https://code.djangoproject.com/ticket/35842) | Outside support | Skipped → failing | Pass | Keep test exclusion |

All 12 baseline processes exited successfully. A baseline can include skips. On 3.37.2 the quoted-key test is skipped in the baseline, then runs and fails with its exclusion disabled. That is evidence for a test exclusion only. Ordered aggregates have multiple subtest failures with the same name. The JSON records preserve duplicates and distinguish setup errors. The suites overlap, so summing their counts would overstate the number of unique tests.

**Why a clean run can mislead.** On 3.47.2 the original condition already selects the modern branch. Forcing that branch changes no decision. The older engine supplies the counterexample. Both historical checks originally protected 3.31.1. Django later raised its minimum version in [ticket 36671](https://code.djangoproject.com/ticket/36671) and [PR 19972](https://github.com/django/django/pull/19972). The [6.1 release notes](https://docs.djangoproject.com/en/6.1/releases/6.1/) confirm the move to 3.37. The thresholds were 3.35.0 and 3.35.5. Neither fallback could apply within the new support range.

## Reproduce the evidence

Run from the project root on Linux with GNU tar, curl, Git, unzip, GCC, uv and a **dynamically linked** system Python 3.12 or 3.13. The experiment executes code from the two pinned Django commits. Use a disposable environment. The normal web service only displays static records and never runs external code.

```sh
lab=$(mktemp -d)
./research/bootstrap.sh "$lab"
python3 -m app.guards "$lab/prior"
python3 -m app.guards "$lab/django"
python3 -m research.replay "$lab" > "$lab/results.json"
diff -u web/src/evidence/replay.json "$lab/results.json"
```

The bootstrap checks the SHA-256 digests of three SQLite amalgamation archives from sqlite.org before building them. Set `PYTHON` to override `/usr/bin/python3`. Each process checks the loaded version. A statically linked runtime that ignores the library override will fail the check.

To validate the historical links, authenticate GitHub CLI with read access to public repositories and run the following commands.

```sh
python3 -m research.history > "$lab/changes.json"
diff -u web/src/evidence/history.json "$lab/changes.json"
```

[CI](../.github/workflows/upstream.yml) repeats both comparisons. The scanner finds literal direct comparisons in Django’s SQLite backend. The experiment uses reviewed source commits, PR links, reasons and targeted test labels. The history reader checks ticket references in the commit and PR, then extracts added or removed predicates from the commit diff. A PR can be associated without being merged via GitHub, as with [14227](https://github.com/django/django/pull/14227). The source of truth for the actual change is [the commit](https://github.com/django/django/commit/98abc0c90e0eb7fe3a71cfa360962cf59605f1d3).

## Limits

This is a retrospective study with known outcomes and a small, deliberately chosen test matrix. Each mutation substitutes a Boolean for exactly one predicate in a temporary archive. It leaves independent restrictions in place. The experiment does not replay the entire upstream patch, run Django’s full test suite, or cover every SQLite build. The support floor is an explicit assumption. Finding a failure falsifies a removal proposal for that environment. Finding none would still require review.
