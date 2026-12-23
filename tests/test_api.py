"""Integration tests for FastAPI endpoints with mocked Firestore & Firebase Auth."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

import pytest
from fastapi.testclient import TestClient

from backend.auth_middleware import AuthenticatedUser, get_current_user
from backend.main import app
from backend.services.demo_data import (
    DEMO_BUILDING_ID,
    build_demo_building_doc,
    generate_demo_readings,
)


class InMemoryStore:
    def __init__(self) -> None:
        self.users: Dict[str, Dict[str, Any]] = {}
        self.buildings: Dict[str, Dict[str, Any]] = {}
        self.readings: Dict[str, List[Dict[str, Any]]] = {}
        self.forecasts: Dict[str, List[Dict[str, Any]]] = {}
        self.anomalies: Dict[str, List[Dict[str, Any]]] = {}
        self.recommendations: Dict[str, List[Dict[str, Any]]] = {}
        self.metrics: Dict[str, List[Dict[str, Any]]] = {}


@pytest.fixture
def store() -> InMemoryStore:
    s = InMemoryStore()
    s.buildings["other-user-bld"] = {
        "buildingId": "other-user-bld",
        "ownerId": "other-uid",
        "buildingName": "Private Building",
        "buildingType": "Office",
        "location": "Remote",
        "description": "",
        "createdAt": datetime.now(timezone.utc),
        "isDemo": False,
    }
    return s


@pytest.fixture
def client(monkeypatch, store: InMemoryStore) -> TestClient:
    from backend.routes import analytics, buildings, health, upload

    def fake_upsert_user(uid, name, email):
        doc = {"userId": uid, "name": name, "email": email, "createdAt": datetime.now(timezone.utc)}
        store.users[uid] = doc
        return doc

    def fake_ensure_demo():
        if DEMO_BUILDING_ID not in store.buildings:
            store.buildings[DEMO_BUILDING_ID] = build_demo_building_doc()
            store.readings[DEMO_BUILDING_ID] = generate_demo_readings(days=7)
        return store.buildings[DEMO_BUILDING_ID]

    def fake_list_buildings(uid, include_demo=True):
        return [
            b
            for b in store.buildings.values()
            if b["ownerId"] == uid or (include_demo and b.get("isDemo"))
        ]

    def fake_get_building(building_id, uid, require_owner=False):
        from fastapi import HTTPException

        b = store.buildings.get(building_id)
        if not b:
            raise HTTPException(status_code=404, detail="Not found")
        if require_owner and (b.get("isDemo") or b.get("ownerId") != uid):
            raise HTTPException(status_code=403, detail="Forbidden")
        if not b.get("isDemo") and b.get("ownerId") != uid:
            raise HTTPException(status_code=403, detail="Forbidden")
        return b

    def fake_create_building(owner_id, building_name, building_type, location, description=""):
        bid = f"bld-{len(store.buildings) + 1}"
        doc = {
            "buildingId": bid,
            "ownerId": owner_id,
            "buildingName": building_name,
            "buildingType": building_type,
            "location": location,
            "description": description,
            "createdAt": datetime.now(timezone.utc),
            "isDemo": False,
        }
        store.buildings[bid] = doc
        store.readings[bid] = []
        return doc

    def fake_save_readings(building_id, records):
        store.readings[building_id] = list(records)
        return len(records)

    def fake_fetch_readings(building_id, start_dt=None, end_dt=None, limit=None, offset=0, descending=False):
        rows = list(store.readings.get(building_id, []))
        if start_dt:
            rows = [r for r in rows if r["timestamp"] >= start_dt]
        if end_dt:
            rows = [r for r in rows if r["timestamp"] <= end_dt]
        rows.sort(key=lambda r: r["timestamp"], reverse=descending)
        total = len(rows)
        if offset:
            rows = rows[offset:]
        if limit:
            rows = rows[:limit]
        return rows, total

    monkeypatch.setattr(health, "upsert_user_profile", fake_upsert_user)
    monkeypatch.setattr(health, "get_building_for_user", fake_get_building)
    monkeypatch.setattr(buildings, "ensure_demo_building_exists", fake_ensure_demo)
    monkeypatch.setattr(buildings, "list_accessible_buildings", fake_list_buildings)
    monkeypatch.setattr(buildings, "get_building_for_user", fake_get_building)
    monkeypatch.setattr(buildings, "create_user_building", fake_create_building)
    monkeypatch.setattr(buildings, "fetch_energy_readings", fake_fetch_readings)
    monkeypatch.setattr(upload, "create_user_building", fake_create_building)
    monkeypatch.setattr(upload, "get_building_for_user", fake_get_building)
    monkeypatch.setattr(upload, "save_energy_readings_batch", fake_save_readings)
    monkeypatch.setattr(upload, "upload_csv_to_storage", lambda **kwargs: "uploads/test/file.csv")
    monkeypatch.setattr(analytics, "get_building_for_user", fake_get_building)
    monkeypatch.setattr(analytics, "fetch_energy_readings", fake_fetch_readings)
    monkeypatch.setattr(analytics, "save_forecasts", lambda bid, fcs: store.forecasts.__setitem__(bid, fcs))
    monkeypatch.setattr(analytics, "fetch_forecasts", lambda bid: store.forecasts.get(bid, []))
    monkeypatch.setattr(analytics, "save_anomalies", lambda bid, anoms: store.anomalies.__setitem__(bid, anoms))
    monkeypatch.setattr(analytics, "fetch_anomalies", lambda bid: store.anomalies.get(bid, []))
    monkeypatch.setattr(analytics, "save_recommendations", lambda bid, recs: store.recommendations.__setitem__(bid, recs))
    monkeypatch.setattr(analytics, "fetch_recommendations", lambda bid: store.recommendations.get(bid, []))
    monkeypatch.setattr(analytics, "save_model_metric", lambda bid, m: store.metrics.setdefault(bid, []).insert(0, m))
    monkeypatch.setattr(analytics, "fetch_model_metrics", lambda bid: store.metrics.get(bid, []))

    yield TestClient(app)
    app.dependency_overrides.clear()


def test_unauthenticated_blocked(client: TestClient):
    resp = client.get("/api/buildings")
    assert resp.status_code == 401


def test_health_endpoint(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_full_authenticated_workflow(client: TestClient):
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        uid="user-1", email="student@example.edu", name="Student Engineer"
    )

    # 1. Sync user
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["userId"] == "user-1"

    # 2. Load Demo Building
    demo = client.post("/api/buildings/demo/load")
    assert demo.status_code == 200
    assert demo.json()["building"]["buildingName"] == "GridSense Demo Building"

    # 3. Private building of another user is blocked
    forbidden = client.get("/api/buildings/other-user-bld/dashboard")
    assert forbidden.status_code == 403

    # 4. Run forecast, anomaly detection, and recommendations on Demo Building
    fc = client.post(f"/api/buildings/{DEMO_BUILDING_ID}/forecast?horizon=12")
    assert fc.status_code == 200
    assert fc.json()["sufficientData"] is True
    assert len(fc.json()["forecasts"]) == 12

    anom = client.post(f"/api/buildings/{DEMO_BUILDING_ID}/anomalies/detect")
    assert anom.status_code == 200
    assert anom.json()["sufficientData"] is True

    recs = client.post(f"/api/buildings/{DEMO_BUILDING_ID}/recommendations/generate")
    assert recs.status_code == 200
    assert recs.json()["count"] >= 1

    dash = client.get(f"/api/buildings/{DEMO_BUILDING_ID}/dashboard?range=ALL")
    assert dash.status_code == 200
    body = dash.json()
    assert body["hasData"] is True
    assert len(body["forecasts"]) == 12
    assert len(body["metrics"]) == 1

    # 5. CSV Preview & Upload
    rows = ["timestamp,electricity_consumption"]
    for h in range(30):
        day = 1 + (h // 24)
        hr = h % 24
        rows.append(f"2026-02-{day:02d}T{hr:02d}:00:00Z,{100 + hr * 5}")
    csv_bytes = ("\n".join(rows)).encode("utf-8")

    prev = client.post(
        "/api/upload/preview",
        files={"file": ("campus.csv", csv_bytes, "text/csv")},
    )
    assert prev.status_code == 200
    assert prev.json()["valid"] is True
    assert prev.json()["validRows"] == 30

    up = client.post(
        "/api/upload/csv",
        data={"buildingName": "Campus Annex", "buildingType": "Lab", "location": "Block B"},
        files={"file": ("campus.csv", csv_bytes, "text/csv")},
    )
    assert up.status_code == 200
    uploaded_id = up.json()["building"]["buildingId"]
    assert up.json()["savedCount"] == 30

    # 6. Invalid CSV rejected cleanly
    bad_up = client.post(
        "/api/upload/csv",
        data={"buildingName": "Bad Building"},
        files={"file": ("bad.csv", b"wrong_col,value\n1,2\n", "text/csv")},
    )
    assert bad_up.status_code == 422
