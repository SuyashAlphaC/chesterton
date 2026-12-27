"""File boundary for a redacted single-vendor extract. Never mutates a policy."""

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .discovery import catalog
from .evidence import replay
from .sample import CHANGE, batch

Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Invoice(Strict):
    id: Text
    vendor: Text
    day: Text
    number: Text
    mandatory_review: bool
    paid: bool
    finding: Text | None
    total_cents: int
    expected_cents: int
    bank_id: Text
    registered_bank_id: Text
    currency: Text
    order_currency: Text
    purchase_order: str
    tax_cents: int
    expected_tax_cents: int


class Extract(Strict):
    risk_unit: Literal["day", "invoice"] = "day"
    rule: Text
    change_date: Text
    daily_expected: dict[str, Annotated[int, Field(ge=0)]]
    invoices: list[Invoice]


def export_sample(key):
    rule = catalog()[key]
    rows, daily = batch(rule)
    return {
        "rule": key,
        "risk_unit": "invoice",
        "change_date": CHANGE.isoformat(),
        "daily_expected": daily,
        "invoices": [dict(**r, vendor=rule["vendor"]) for r in rows],
    }


def analyze(data):
    bundle = Extract.model_validate(data)
    rule = catalog()[bundle.rule]
    if any(row.vendor != rule["vendor"] for row in bundle.invoices):
        raise ValueError("Mixed or mismatched vendor scope")
    return replay(
        rule,
        [r.model_dump(exclude={"vendor"}) for r in bundle.invoices],
        bundle.daily_expected,
        date.fromisoformat(bundle.change_date),
        unit=bundle.risk_unit,
    )[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--example", choices=catalog())
    args.add_argument("--evaluate", type=Path)
    options = parser.parse_args()
    print(
        json.dumps(
            export_sample(options.example)
            if options.example
            else analyze(json.loads(options.evaluate.read_text())),
            indent=2,
        )
    )
