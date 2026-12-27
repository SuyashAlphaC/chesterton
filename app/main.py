"""Local simulation. Identities are demo roles, never production credentials."""

import hashlib
import json
import os
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .discovery import catalog
from .evidence import decide, replay
from .sample import CHANGE, batch

RULES = catalog()
# Separate public identities to demonstrate the owner check in a sandbox.
CODES = {
    "Maya Chen": "2041",
    "Arjun Shah": "3572",
    "Elena Park": "4603",
    "Sam Rivera": "5184",
}
Workspace = Annotated[UUID, Header(alias="X-Workspace")]


@contextmanager
def db():
    con = sqlite3.connect(os.getenv("CHESTERTON_DB", "chesterton.sqlite"), timeout=8)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()


@asynccontextmanager
async def lifespan(app):
    with db() as con:
        con.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS policy(
          space TEXT, rule TEXT, version INTEGER, retired INTEGER, injected INTEGER,
          snapshot TEXT, PRIMARY KEY(space,rule));
        CREATE TABLE IF NOT EXISTS audit(
          seq INTEGER PRIMARY KEY, space TEXT, rule TEXT, version INTEGER,
          action TEXT, actor TEXT, at TEXT, snapshot TEXT, evidence TEXT,
          UNIQUE(space,rule,version));
        """)
    yield


app = FastAPI(title="Chesterton · invoice sandbox", lifespan=lifespan)


@lru_cache(maxsize=40)
def evaluate(key, injected=False):
    if key not in RULES:
        raise HTTPException(404, "Unknown rule")
    rule = RULES[key]
    rows, expected = batch(rule)
    if injected:
        row = {
            **rows[-1],
            "id": "SIM-REGRESSION",
            "paid": False,
            "mandatory_review": False,
            "finding": "Confirmed billing error",
        }
        row.update(
            {
                "duplicate": {"number": rows[-1]["number"]},
                "bank": {"bank_id": "BA9"},
                "po": {"purchase_order": ""},
                "tax": {"tax_cents": 1600},
                "amount": {"total_cents": 52000},
                "currency": {"currency": "JPY"},
            }[rule["signal"]]
        )
        rows.append(row)
        expected[row["day"]] += 1
    report, traces = replay(rule, rows, expected, CHANGE)
    report["snapshot"] = hashlib.sha256(
        json.dumps([report, rows, expected], sort_keys=True).encode()
    ).hexdigest()
    return report, traces


def current(key, state):
    injected = bool(state and state["injected"])
    report, _ = evaluate(key, injected)
    retired = bool(
        state
        and state["retired"]
        and state["snapshot"] == report["snapshot"]
        and report["status"] == "Candidate"
    )
    return {
        **report,
        "status": "Retired" if retired else report["status"],
        "injected": injected,
        "version": state["version"] if state else 0,
    }


def lookup(con, space, key):
    state = con.execute(
        "SELECT * FROM policy WHERE space=? AND rule=?", (str(space), key)
    ).fetchone()
    return current(key, state)


@app.get("/api/health")
def health():
    with db() as con:
        con.execute("SELECT 1 FROM policy LIMIT 1")
    return {"ready": True}


@app.get("/api/inventory")
def inventory(space: Workspace):
    with db() as con:
        con.execute("BEGIN")
        states = {
            r["rule"]: r
            for r in con.execute("SELECT * FROM policy WHERE space=?", (str(space),))
        }
        events = con.execute(
            "SELECT rule,version,action,actor,at,snapshot,evidence FROM audit WHERE space=? ORDER BY seq DESC",
            (str(space),),
        ).fetchall()
    return {
        "rules": [current(k, states.get(k)) for k in RULES],
        "events": [{**e, "evidence": json.loads(e["evidence"])} for e in events],
        "demo_accounts": CODES,
    }


@app.get("/api/rules/{key}/shadow")
def shadow(key: str, space: Workspace):
    with db() as con:
        report = lookup(con, space, key)
    _, traces = evaluate(key, report["injected"])
    return {
        "report": report,
        "traces": [
            {**t, "current": decide(t, report["status"] != "Retired")} for t in traces
        ],
    }


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=0, strict=True)
    snapshot: str
    action: Literal["retire", "rollback", "inject", "clear"]
    actor: str = "Demo operator"
    code: str = ""


@app.post("/api/rules/{key}/actions")
def act(key: str, body: Command, space: Workspace):
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        r = lookup(con, space, key)
        if (r["version"], r["snapshot"]) != (body.version, body.snapshot):
            raise HTTPException(
                409, "Evidence changed. Refresh and review the new snapshot."
            )
        action = body.action
        retired = r["status"] == "Retired"
        injected = r["injected"]
        actor = "Demo operator"
        if action == "retire":
            if body.actor != r["owner"] or CODES.get(body.actor) != body.code:
                raise HTTPException(
                    403, "Only the assigned owner can approve with their demo PIN."
                )
            if r["status"] != "Candidate":
                raise HTTPException(409, "This rule is not eligible.")
            actor = body.actor
            retired = True
        elif action == "rollback":
            if not retired:
                raise HTTPException(409, "This rule is already enforced.")
            retired = False
        else:
            if injected == (action == "inject"):
                raise HTTPException(409, "Simulation already in this state.")
            injected = not injected
            if retired:
                action = "auto-restore"
                actor = "Upstream monitor"
            retired = False
        version = r["version"] + 1
        updated, _ = evaluate(key, injected)
        snapshot = updated["snapshot"]
        con.execute(
            "INSERT OR REPLACE INTO policy VALUES (?,?,?,?,?,?)",
            (str(space), key, version, retired, injected, snapshot),
        )
        evidence = {
            k: updated[k]
            for k in (
                "received",
                "hits",
                "unsafe",
                "changed",
                "upper",
                "weekly_minutes",
                "owner",
                "why",
            )
        }
        con.execute(
            "INSERT INTO audit(space,rule,version,action,actor,at,snapshot,evidence) VALUES (?,?,?,?,?,?,?,?)",
            (
                str(space),
                key,
                version,
                action,
                actor,
                datetime.now(UTC).isoformat(),
                snapshot,
                json.dumps(evidence),
            ),
        )
        return lookup(con, space, key)


dist = Path(__file__).resolve().parents[1] / "web" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="web")
