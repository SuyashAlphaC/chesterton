from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("CHESTERTON_DB", str(tmp_path / "db.sqlite"))
    with TestClient(app, headers={"X-Workspace": str(uuid4())}) as c:
        yield c


def read(c):
    return c.get("/api/inventory").json()


def do(c, r, action="retire", **kwargs):
    body = {
        "action": action,
        "version": r["version"],
        "snapshot": r["snapshot"],
        "actor": r["owner"],
        "code": read(c)["demo_accounts"][r["owner"]],
    }
    return c.post(f"/api/rules/{r['id']}/actions", json={**body, **kwargs})


def test_permissions_and_concurrent_approvals(client):
    r = read(client)["rules"][0]
    assert do(client, r, actor="Elena Park", code="4603").status_code == 403
    assert do(client, r, code="0000").status_code == 403
    assert do(client, r, snapshot="old").status_code == 409
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: do(client, r).status_code, range(2))) == [
            200,
            409,
        ]
    state = read(client)
    assert len(state["events"]) == 1 and state["events"][0]["actor"] == r["owner"]
    assert state["rules"][0]["status"] == "Retired"
    assert (
        client.get("/api/inventory", headers={"X-Workspace": str(uuid4())}).json()[
            "events"
        ]
        == []
    )
    assert do(client, state["rules"][0], "rollback").json()["status"] == "Candidate"


def test_auto_restore_and_reapproval(client):
    r = read(client)["rules"][0]
    path = "/api/rules/AP-001/shadow"
    retired = do(client, r).json()
    traces = client.get(path).json()["traces"]
    assert sum(t["current"] == "Approve" for t in traces) == r["changed"]
    active = do(client, retired, "inject").json()
    assert active["status"] == "Keep" and active["hits"] == 1
    assert read(client)["events"][0]["action"] == "auto-restore"
    assert all(t["current"] == "Review" for t in client.get(path).json()["traces"])
    candidate = do(client, active, "clear").json()
    assert candidate["status"] == "Candidate"
    assert do(client, r).status_code == 409


def test_ineligible_cannot_retire(client):
    for r in read(client)["rules"][5:]:
        assert do(client, r).status_code == 409
    assert read(client)["events"] == []
