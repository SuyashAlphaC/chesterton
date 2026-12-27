"""Recover narrow, attributable patterns. A curated binding is required for activation."""

import ast
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "fixtures"
REASONS = {
    "duplicate": (
        "Duplicate invoice check",
        "duplicate submissions",
        "normalized invoice number already seen for vendor",
    ),
    "amount": (
        "Invoice amount check",
        "amount discrepancies",
        "total_cents != expected_cents",
    ),
    "bank": (
        "Bank account check",
        "bank account changes",
        "bank_id != registered_bank_id",
    ),
    "po": (
        "Purchase order check",
        "missing purchase orders",
        "purchase_order is empty",
    ),
    "currency": ("Currency check", "currency mismatches", "currency != order_currency"),
    "tax": (
        "Tax calculation check",
        "tax discrepancies",
        "abs(tax_cents - expected_tax_cents) > 1",
    ),
}


def discover(root=ROOT):
    source = (root / "legacy.py").read_text()
    for node in ast.walk(ast.parse(source)):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "manual_review"
            and len(node.args) == 2
            and all(
                isinstance(a, ast.Constant) and isinstance(a.value, str)
                for a in node.args
            )
        ):
            yield (
                node.args[0].value,
                node.args[1].value,
                "Code",
                f"legacy.py:{node.lineno}",
                ast.get_source_segment(source, node),
            )
    for file, key, kind, pattern in [
        ("tickets", "summary", "Ticket", r"Review (.+?) invoices because of (.+)\."),
        ("chat", "text", "Chat", r"Please manually check (.+?) for (.+)\."),
    ]:
        for record in json.loads((root / f"{file}.json").read_text()):
            m = re.fullmatch(pattern, record[key])
            if m:
                for name, (_, description, _) in REASONS.items():
                    if description == m[2]:
                        yield m[1], name, kind, record["id"], record[key]
    grouped = defaultdict(set)
    with (root / "overrides.csv").open() as stream:
        for entry in csv.DictReader(stream):
            if entry["action"] == "review":
                grouped[entry["vendor"], entry["reason"]].add(entry["invoice"])
    for (vendor, signal), ids in grouped.items():
        if len(ids) >= 2:
            yield (
                vendor,
                signal,
                "Override",
                "overrides.csv",
                f"Manual reviews for {signal} on invoices {', '.join(sorted(ids))}",
            )


def catalog(root=ROOT):
    found = defaultdict(list)
    for vendor, signal, source, ref, excerpt in discover(root):
        found[vendor, signal].append({"source": source, "ref": ref, "excerpt": excerpt})
    rules = {}
    for key, vendor, signal, owner, minutes, change in json.loads(
        (root / "controls.json").read_text()
    ):
        matches = found[vendor, signal]
        if (
            key in rules
            or len(matches) != 1
            or not owner
            or minutes <= 0
            or vendor in {r["vendor"] for r in rules.values()}
        ):
            raise ValueError(f"Review source binding for {vendor}")
        name, reason, predicate = REASONS[signal]
        rules[key] = dict(
            id=key,
            vendor=vendor,
            signal=signal,
            owner=owner,
            minutes=minutes,
            change=change,
            title=name,
            reason=reason,
            predicate=predicate,
            **matches[0],
        )
    return rules
