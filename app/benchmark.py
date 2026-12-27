"""Expected labels live outside the evaluator. Compare two deliberately naive alternatives."""

import json
import random
from collections import Counter

from .discovery import catalog
from .evidence import replay
from .sample import CHANGE, batch


def benchmark(seeds):
    scores = {
        name: Counter(tp=0, fp=0, fn=0, tn=0)
        for name in ("paid_only", "raw_zero_only", "chesterton")
    }
    invoices = 0
    for seed in seeds:
        for key, rule in catalog().items():
            report, _ = replay(rule, *batch(rule, seed), CHANGE)
            invoices += report["received"]
            eligible = key in {"AP-001", "AP-002", "AP-003", "AP-004", "AP-005"}
            for method, pick in zip(
                scores,
                (
                    not report["paid_hits"],
                    not report["hits"],
                    report["status"] == "Candidate",
                ),
                strict=True,
            ):
                scores[method][
                    ("t" if pick == eligible else "f") + ("p" if pick else "n")
                ] += 1
    return {"post_change_invoices": invoices, "results": scores}


def clustered(trials=200):
    """A live amount defect hits a whole day with probability 1/28 each day."""
    false_candidates = {"invoice": 0, "day": 0}
    rule = catalog()["AP-002"]
    for seed in range(trials):
        rows, ledger = batch(rule, seed)
        rng = random.Random(seed + 71000)
        failed = {
            d for d in ledger if d >= CHANGE.isoformat() and rng.random() < 1 / 28
        }
        for row in rows:
            if row["day"] in failed:
                row.update(
                    total_cents=50000, finding="Confirmed billing error", paid=False
                )
        for unit in false_candidates:
            report, _ = replay(rule, rows, ledger, CHANGE, unit=unit)
            false_candidates[unit] += report["status"] == "Candidate"
    return {"trials": trials, "false_candidates": false_candidates}


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "demo": benchmark([17]),
                "stress": benchmark(range(30)),
                "clustered": clustered(),
            },
            indent=2,
        )
    )
