from fastapi.testclient import TestClient
from backend.main import app
from backend.db import connection
from backend.security import hash_password
from backend.rate_limit import reset_rate_limits_for_tests
from backend.services.impact import estimate
import pytest

@pytest.fixture
def client(tmp_path,monkeypatch):
    reset_rate_limits_for_tests()
    monkeypatch.setenv("REVIVE_DB_PATH",str(tmp_path/"r3.sqlite3"))
    with TestClient(app) as c:
        yield c

def household(client,email):
    res=client.post("/api/auth/register",json={"name":"Example User","email":email,"password":"TestPass123!"})
    assert res.status_code==201,res.text
    return {"Authorization":"Bearer "+res.json()["access_token"]}

def partner(client):
    with connection() as db:
        db.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",("Demo Partner","partner@example.com",hash_password("DemoPass123!"),"organisation"))
    r=client.post("/api/auth/login",json={"email":"partner@example.com","password":"DemoPass123!"})
    assert r.status_code==200,r.text
    return {"Authorization":"Bearer "+r.json()["access_token"]}

def test_reuse_points_and_duplicate(client):
    user=household(client,"reuse@example.com"); other=household(client,"other@example.com")
    saved=client.post("/api/items",headers=user,json={"name":"Plastic container","category":"Plastic","condition":"good","selected_action":"REUSE"})
    assert saved.status_code==201,saved.text
    payload={"source":"item","source_id":saved.json()["id"],"weight_kg":1,"material":"Mixed plastics","confirmed":True}
    assert client.get("/api/impact/mine",headers=user).json()["lifetime"]["points"]==0
    assert client.post("/api/impact/record",headers=other,json=payload).status_code==403
    assert client.post("/api/impact/record",headers=user,json=payload).status_code==201
    assert client.post("/api/impact/record",headers=user,json=payload).status_code==409
    result=client.get("/api/impact/mine",headers=user).json()
    assert result["lifetime"]["points"]==30
    assert result["lifetime"]["waste_kg"]==1
    assert result["lifetime"]["co2_kg"]==estimate("Mixed plastics","REUSE",1)[0]
    assert client.get("/api/impact/leaderboard",headers=other).json()["leaders"][0]["name"].startswith("Eco Member #")
    assert client.get("/api/impact/report",headers=user).content.startswith(b"%PDF")
    assert client.get("/api/impact/mine",headers=other).json()["lifetime"]["points"]==0

def test_pickup_completion_and_report(client):
    user=household(client,"donor@example.com"); org=partner(client)
    r=client.post("/api/pickups",headers=user,json={"item_name":"Used shirt","category":"Clothing","action":"DONATE","organization_name":"Demo Partner","area":"Test city","demo_partner":True})
    assert r.status_code==201,r.text
    pid=r.json()["id"]
    payload={"source":"pickup","source_id":pid,"weight_kg":0.5,"material":"Clothing / household textiles","confirmed":True}
    assert client.post("/api/impact/record",headers=user,json=payload).status_code==409
    for status in ["accepted","completed"]:
        assert client.patch(f"/api/pickups/{pid}/status",headers=org,json={"status":status}).status_code==200
    result=client.get("/api/impact/mine",headers=user).json()
    assert result["lifetime"]["points"]==40 and result["lifetime"]["missing_weight"]==1
    assert client.post("/api/impact/record",headers=user,json=payload).status_code==201
    assert client.get("/api/impact/mine",headers=user).json()["lifetime"]["points"]==40
    assert client.get("/api/impact/mine",headers=user).json()["lifetime"]["co2_kg"]==1
    assert client.get("/api/impact/mine",headers=org).status_code==403
    assert client.get("/api/impact/mine",headers=user,params={"month":"bad"}).status_code==422
    assert client.get("/api/pickups/"+str(pid)+"/receipt",headers=user).content.startswith(b"%PDF")
