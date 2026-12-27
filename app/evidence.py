"""Evaluate a frozen input snapshot, without payment side effects."""

from collections import Counter
from datetime import date, timedelta
from math import expm1, log

RISK = 0.01
DAYS = 56


def detect(row, signal, seen):
    number = row["number"].strip().casefold()
    checks = {
        "duplicate": number in seen,
        "amount": row["total_cents"] != row["expected_cents"],
        "bank": row["bank_id"] != row["registered_bank_id"],
        "currency": row["currency"] != row["order_currency"],
        "po": not row["purchase_order"].strip(),
        "tax": abs(row["tax_cents"] - row["expected_tax_cents"]) > 1,
    }
    seen.add(number)
    return checks[signal]


def decide(row, enabled):
    if enabled or row["mandatory_review"]:
        return "Review"
    return "Approve"


def zero_bound(units):
    """P(0 observed) = (1-p)^units. Invert at a one-sided 5% tail."""
    return -expm1(log(0.05) / units) if units else None


def replay(rule, rows, expected, change, unit="invoice"):
    """One vendor per stream. Preserve ingestion order, including rejected invoices."""
    if unit not in ("invoice", "day"):
        raise ValueError("Unknown risk unit")
    seen = set()
    counts = Counter()
    weeks = [{"received": 0, "hits": 0} for _ in range(12)]
    traces = []
    paid_hits = historic = hits = unsafe = unknown = changed = 0
    ids = set()
    start = change - timedelta(days=28)
    days = {(start + timedelta(days=d)).isoformat() for d in range(84)}
    previous = start
    for row in rows:
        day = date.fromisoformat(row["day"])
        if (
            row["day"] not in days
            or day < previous
            or row["id"] in ids
            or not row["number"].strip()
        ):
            raise ValueError("Invalid date, ordering, invoice ID or invoice number")
        previous = day
        ids.add(row["id"])
        counts[row["day"]] += 1
        match = detect(row, rule["signal"], seen)
        week = weeks[(day - start).days // 7]
        week["received"] += 1
        week["hits"] += int(match)
        if day < change:
            historic += int(match)
            continue
        hits += int(match)
        paid_hits += int(match and row["paid"])
        before, after = decide(row, True), decide(row, False)
        diff = before != after
        changed += diff
        missing = row["finding"] is None
        unknown += missing
        harm = diff and (match or (not missing and row["finding"] != "Clear"))
        unsafe += harm
        traces.append(dict(**row, match=match, before=before, after=after, unsafe=harm))
    n = len(traces)
    complete = set(expected) == days and all(
        counts[d] == expected[d] and counts[d] > 0 for d in days
    )
    # One-sided 95% upper confidence limit for zero observed events (iid model).
    release_days = {t["day"] for t in traces if t["before"] != t["after"]}
    incoming_units = n if unit == "invoice" else DAYS
    release_units = changed if unit == "invoice" else len(release_days)
    bound = zero_bound(incoming_units) if not hits and complete else None
    release_bound = (
        zero_bound(release_units) if not unsafe and not unknown and complete else None
    )
    if hits:
        status, why = (
            "Keep",
            f"{hits} incoming invoices still triggered the reason for this rule.",
        )
    elif unsafe:
        status, why = (
            "Blocked",
            f"Removing review would release {unsafe} invoices with other confirmed issues.",
        )
    elif not complete:
        status, why = (
            "Inconclusive",
            "Daily intake does not reconcile with the independent ledger.",
        )
    elif not historic:
        status, why = (
            "Inconclusive",
            "No pre-change hits. The detector lacks a positive control.",
        )
    elif unknown:
        status, why = (
            "Inconclusive",
            "At least one invoice still lacks an independent review outcome.",
        )
    elif (
        bound is None or bound >= RISK or release_bound is None or release_bound >= RISK
    ):
        status, why = (
            "Inconclusive",
            f"Too few independent {unit}s to put the 95% upper bound below 1%.",
        )
    else:
        status, why = (
            "Candidate",
            "The upstream check went quiet and replay found no unsafe approvals. Owner review is required.",
        )
    return {
        **rule,
        "status": status,
        "why": why,
        "weeks": weeks,
        "historic": historic,
        "hits": hits,
        "paid_hits": paid_hits,
        "complete": complete,
        "unknown": unknown,
        "unsafe": unsafe,
        "changed": changed,
        "received": n,
        "risk_unit": unit,
        "upper": bound,
        "day_upper": zero_bound(DAYS) if not hits and complete else None,
        "release_upper": release_bound,
        "weekly_minutes": changed * rule["minutes"] / 8,
        "change_date": change.isoformat(),
        "end": (change + timedelta(days=DAYS - 1)).isoformat(),
    }, traces
