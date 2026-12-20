import pytest
from backend.services import organization_service as svc

def test_actual_api_feature_becomes_named_marker(monkeypatch):
    monkeypatch.setenv("GEOAPIFY_API_KEY", "TEST-ONLY")
    class R:
        def raise_for_status(self): return None
        def json(self):
            return {"features":[{"properties":{"name":"Example Computer Repair","formatted":"Example Address","place_id":"test123","categories":["commercial.elektronics"]},"geometry":{"coordinates":[82.25,17.00]}}]}
    monkeypatch.setattr(svc.requests, "get", lambda *args,**kwargs:R())
    places,err=svc._geoapify_candidates(17.00,82.25,"repair",25000,"Electronics")
    assert not err
    assert places[0]["name"]=="Example Computer Repair"
    assert places[0]["latitude"]==17.0 and places[0]["longitude"]==82.25
    assert places[0]["match_strength"]=="possible"  # NEVER invent verified partner status

def test_configuration_status_no_secret(client=None):
    from fastapi.testclient import TestClient
    from backend.main import app
    with TestClient(app) as t:
        data=t.get("/api/organizations/config").json()
        assert "geoapify_configured" in data
        assert "api_key" not in str(data).lower()
