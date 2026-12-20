"""Merged R3/R4 checks: access, completion, audit, throttling and additive migration."""
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.db import connection, initialize
from backend.security import hash_password
from backend.rate_limit import API_LIMIT, reset_rate_limits_for_tests


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("REVIVE_DB_PATH", str(tmp_path / "integrated.sqlite3"))
    reset_rate_limits_for_tests()
    with TestClient(app) as c:
        yield c


def create_household(client, email):
    r = client.post("/api/auth/register", json={
        "name": "Sandbox Household", "email": email, "password": "DemoPass123!"
    })
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def create_staff(client, role, email):
    with connection() as db:
        db.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
                   ("Sandbox " + role, email, hash_password("DemoPass123!"), role))
    r = client.post("/api/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def test_impact_audit_access_and_logout(client):
    owner = create_household(client, "owner@example.com")
    stranger = create_household(client, "stranger@example.com")
    admin = create_staff(client, "admin", "audit@example.com")
    partner = create_staff(client, "organisation", "partner@example.com")

    for path in ("mine", "leaderboard", "report"):
        assert client.get("/api/impact/" + path).status_code == 401
        for staff in (admin, partner):
            assert client.get("/api/impact/" + path, headers=staff).status_code == 403

    saved = client.post("/api/items", headers=owner, json={
        "name": "Reusable metal container", "category": "Metal",
        "condition": "good", "selected_action": "REUSE"
    })
    assert saved.status_code == 201
    data = dict(source="item", source_id=saved.json()["id"], weight_kg=1,
                material="Mixed metals", confirmed=True)
    assert client.post("/api/impact/record", json=data).status_code == 401
    assert client.post("/api/impact/record", headers=partner, json=data).status_code == 403
    assert client.post("/api/impact/record", headers=stranger, json=data).status_code == 403
    assert client.post("/api/impact/record", headers=owner, json={**data, "weight_kg": -1}).status_code == 422
    assert client.post("/api/impact/record", headers=owner, json={**data, "material": "Mixed paper"}).status_code == 422
    assert client.post("/api/impact/record", headers=owner, json=data).status_code == 201
    assert client.post("/api/impact/record", headers=owner, json=data).status_code == 409

    assert client.get("/api/admin/audit", headers=owner).status_code == 403
    assert client.get("/api/admin/audit", headers=partner).status_code == 403
    r = client.get("/api/admin/audit", headers=admin)
    assert r.status_code == 200
    events = [x for x in r.json()["audit"] if x["action"] == "record_impact"]
    assert len(events) == 1
    assert events[0]["user_role"] == "user"
    assert events[0]["target"] == "item:" + str(saved.json()["id"])
    assert events[0]["created_at"]
    assert "password_hash" not in r.text and "access_token" not in r.text
    assert client.post("/api/auth/logout", headers=owner).status_code == 200
    assert client.get("/api/impact/mine", headers=owner).status_code == 401


def test_repair_and_recycle_rewards(client):
    owner = create_household(client, "household@example.com")
    partner = create_staff(client, "organisation", "partner@example.com")
    for action, expected in (("REPAIR", 50), ("RECYCLE", 20)):
        r = client.post("/api/pickups", headers=owner, json={
            "item_name": "Damaged metal pan", "category": "Metal", "action": action,
            "organization_name": "Demo partner", "area": "Example city", "demo_partner": True,
        })
        assert r.status_code == 201
        pid = r.json()["id"]
        assert client.patch(f"/api/pickups/{pid}/status", headers=partner, json={"status": "completed"}).status_code == 409
        assert client.patch(f"/api/pickups/{pid}/status", headers=partner, json={"status": "accepted"}).status_code == 200
        assert client.patch(f"/api/pickups/{pid}/status", headers=partner, json={"status": "completed"}).status_code == 200
        assert client.patch(f"/api/pickups/{pid}/status", headers=partner, json={"status": "completed"}).status_code == 409
        payload = dict(source="pickup", source_id=pid, weight_kg=2, material="Unknown", confirmed=True)
        record = client.post("/api/impact/record", headers=owner, json=payload)
        assert record.status_code == 201
        assert record.json()["points"] == expected
        assert record.json()["co2_kg"] is None
    result = client.get("/api/impact/mine", headers=owner).json()["lifetime"]
    assert result["points"] == 70
    assert result["waste_kg"] == 4 and result["missing_co2"] == 2


def test_r3_endpoints_inherit_r4_rate_limit(client):
    owner = create_household(client, "limits@example.com")
    for _ in range(API_LIMIT):
        assert client.get("/api/impact/mine", headers=owner).status_code == 200
    r = client.get("/api/impact/mine", headers=owner)
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0


def test_additive_schema_keeps_existing_accounts_and_items(client):
    owner = create_household(client, "legacy@example.com")
    saved = client.post("/api/items", headers=owner, json={
        "name": "Legacy book", "category": "Books", "selected_action": "REUSE"
    })
    assert saved.status_code == 201
    # Simulate the pre-R3 database (existing R4 tables but no impact table).
    with connection() as db:
        db.execute("DROP TABLE impact_details")
    initialize()
    assert client.get("/api/auth/me", headers=owner).status_code == 200
    items = client.get("/api/items/mine", headers=owner).json()["items"]
    assert items[0]["id"] == saved.json()["id"]
    pending = client.get("/api/impact/mine", headers=owner).json()["pending"]
    assert pending[0]["source_id"] == saved.json()["id"]
