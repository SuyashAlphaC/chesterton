"""Synthetic upstream ledger and separately adjudicated outcomes for the demo."""

import random
from datetime import date, timedelta

CHANGE = date(2026, 10, 1)
START = CHANGE - timedelta(days=28)
END = CHANGE + timedelta(days=55)


def batch(rule, seed=17):
    idx = int(rule["id"][3:])
    rng = random.Random(997 * seed + idx)
    rows = []
    expected = {}
    for d in range(84):
        day = (START + timedelta(days=d)).isoformat()
        n = rng.randint(9, 19) if idx != 15 else rng.randint(2, 4)
        expected[day] = n
        if idx == 16 and d == 55:
            continue
        for j in range(n):
            ref = f"{idx:02}-{d:02}-{j:02}"
            row = {
                "day": day,
                "id": "INV-" + ref,
                "number": ref,
                "total_cents": 24000,
                "expected_cents": 24000,
                "bank_id": "BA1",
                "registered_bank_id": "BA1",
                "currency": "USD",
                "order_currency": "USD",
                "purchase_order": "P-" + ref,
                "tax_cents": 1200,
                "expected_tax_cents": 1200,
                "mandatory_review": rng.random() < 0.065,
            }
            # Generate defects before the intervention. No code in the evaluator sees these cohorts.
            bad = j > 0 and (
                (d < 28 and idx != 17 and (rng.random() < 0.045 or d == 1 and j == 1))
                or (6 <= idx <= 14 and (rng.random() < 0.035 or d == 50 and j == 1))
            )
            if bad:
                row.update(
                    {
                        "duplicate": {"number": f" {idx:02}-{d:02}-00 "},
                        "amount": {"total_cents": 34000},
                        "bank": {"bank_id": "BA2"},
                        "tax": {"tax_cents": 1240},
                        "po": {"purchase_order": ""},
                        "currency": {"currency": "EUR"},
                    }[rule["signal"]]
                )
            other = idx in (19, 20) and d in (42, 72) and j == 4
            if other:
                row["mandatory_review"] = False
            row["finding"] = (
                "Invalid delivery receipt"
                if other
                else "Confirmed billing error"
                if bad
                else "Clear"
            )
            if idx == 18 and d == 81 and j == 1:
                row["finding"] = None
            row["paid"] = row["finding"] == "Clear"
            rows.append(row)
    return rows, expected
