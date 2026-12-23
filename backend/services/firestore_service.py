"""Firestore database access layer for GridSense AI collections."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from google.cloud.firestore_v1 import FieldFilter

from backend.firebase_config import get_firestore_client
from backend.services.demo_data import (
    DEMO_BUILDING_ID,
    build_demo_building_doc,
    generate_demo_readings,
)


def _ensure_utc(dt: Any) -> datetime:
    if isinstance(dt, datetime):
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
    if isinstance(dt, str):
        parsed = datetime.fromisoformat(dt.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


def upsert_user_profile(user_id: str, name: str, email: str) -> Dict[str, Any]:
    db = get_firestore_client()
    ref = db.collection("users").document(user_id)
    snap = ref.get()
    if snap.exists:
        data = snap.to_dict()
        return data
    doc_data = {
        "userId": user_id,
        "name": name,
        "email": email,
        "createdAt": datetime.now(timezone.utc),
    }
    ref.set(doc_data, merge=True)
    return doc_data


def ensure_demo_building_exists() -> Dict[str, Any]:
    """Idempotently ensure GridSense Demo Building and its historical readings exist in Firestore."""
    db = get_firestore_client()
    building_ref = db.collection("buildings").document(DEMO_BUILDING_ID)
    snap = building_ref.get()
    if not snap.exists:
        building_doc = build_demo_building_doc()
        building_ref.set(building_doc)
    else:
        building_doc = snap.to_dict()

    existing = list(
        db.collection("energy_readings")
        .where(filter=FieldFilter("buildingId", "==", DEMO_BUILDING_ID))
        .limit(1)
        .stream()
    )
    if not existing:
        readings = generate_demo_readings(days=30)
        save_energy_readings_batch(DEMO_BUILDING_ID, readings)

    return building_doc


def list_accessible_buildings(user_id: str, include_demo: bool = True) -> List[Dict[str, Any]]:
    """List buildings owned by `user_id` plus shared demo buildings if requested."""
    db = get_firestore_client()
    buildings_by_id: Dict[str, Dict[str, Any]] = {}

    own_docs = (
        db.collection("buildings")
        .where(filter=FieldFilter("ownerId", "==", user_id))
        .stream()
    )
    for d in own_docs:
        data = d.to_dict()
        buildings_by_id[data.get("buildingId", d.id)] = data

    if include_demo:
        demo_docs = (
            db.collection("buildings")
            .where(filter=FieldFilter("isDemo", "==", True))
            .stream()
        )
        for d in demo_docs:
            data = d.to_dict()
            buildings_by_id[data.get("buildingId", d.id)] = data

    results = list(buildings_by_id.values())
    results.sort(key=lambda b: _ensure_utc(b.get("createdAt")), reverse=True)
    return results


def get_building_for_user(
    building_id: str,
    user_id: str,
    require_owner: bool = False,
) -> Dict[str, Any]:
    """Fetch a building and verify the user is authorized to read (or mutate) it."""
    db = get_firestore_client()
    snap = db.collection("buildings").document(building_id).get()
    if not snap.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Building '{building_id}' was not found.",
        )

    building = snap.to_dict()
    is_demo = bool(building.get("isDemo", False))
    owner_id = building.get("ownerId")

    if require_owner:
        if is_demo or owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have write permission for this building.",
            )
    else:
        if not is_demo and owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access this building.",
            )
    return building


def create_user_building(
    owner_id: str,
    building_name: str,
    building_type: str = "Commercial / Academic",
    location: str = "Unspecified",
    description: str = "",
) -> Dict[str, Any]:
    db = get_firestore_client()
    building_id = f"bld-{uuid.uuid4().hex[:12]}"
    doc_data = {
        "buildingId": building_id,
        "ownerId": owner_id,
        "buildingName": building_name.strip(),
        "buildingType": building_type.strip() or "Commercial / Academic",
        "location": location.strip() or "Unspecified",
        "description": description.strip(),
        "createdAt": datetime.now(timezone.utc),
        "isDemo": False,
    }
    db.collection("buildings").document(building_id).set(doc_data)
    return doc_data


def save_energy_readings_batch(
    building_id: str,
    readings: List[Dict[str, Any]],
    batch_size: int = 400,
) -> int:
    """Write energy reading documents in Firestore batches (never oversized single docs)."""
    db = get_firestore_client()
    total_saved = 0
    for idx in range(0, len(readings), batch_size):
        chunk = readings[idx : idx + batch_size]
        batch = db.batch()
        for item in chunk:
            doc_id = item.get("readingId") or f"{building_id}_{uuid.uuid4().hex[:10]}"
            ref = db.collection("energy_readings").document(doc_id)
            batch.set(ref, item, merge=True)
        batch.commit()
        total_saved += len(chunk)
    return total_saved


def fetch_energy_readings(
    building_id: str,
    start_dt: Optional[datetime] = None,
    end_dt: Optional[datetime] = None,
    limit: Optional[int] = None,
    offset: int = 0,
    descending: bool = False,
) -> Tuple[List[Dict[str, Any]], int]:
    """Retrieve energy readings for a building, filtered chronologically with optional pagination."""
    db = get_firestore_client()
    query = db.collection("energy_readings").where(
        filter=FieldFilter("buildingId", "==", building_id)
    )
    if start_dt is not None:
        query = query.where(filter=FieldFilter("timestamp", ">=", _ensure_utc(start_dt)))
    if end_dt is not None:
        query = query.where(filter=FieldFilter("timestamp", "<=", _ensure_utc(end_dt)))

    docs = [d.to_dict() for d in query.stream()]
    docs.sort(key=lambda r: _ensure_utc(r.get("timestamp")), reverse=descending)
    total_count = len(docs)

    if offset > 0:
        docs = docs[offset:]
    if limit is not None and limit > 0:
        docs = docs[:limit]

    return docs, total_count


def _replace_collection_for_building(
    collection_name: str,
    building_id: str,
    id_field: str,
    records: List[Dict[str, Any]],
    batch_size: int = 400,
) -> None:
    db = get_firestore_client()
    existing = list(
        db.collection(collection_name)
        .where(filter=FieldFilter("buildingId", "==", building_id))
        .stream()
    )
    for idx in range(0, len(existing), batch_size):
        batch = db.batch()
        for snap in existing[idx : idx + batch_size]:
            batch.delete(snap.reference)
        batch.commit()

    for idx in range(0, len(records), batch_size):
        batch = db.batch()
        for item in records[idx : idx + batch_size]:
            doc_id = item[id_field]
            batch.set(db.collection(collection_name).document(doc_id), item)
        batch.commit()


def save_forecasts(building_id: str, forecasts: List[Dict[str, Any]]) -> None:
    _replace_collection_for_building("forecasts", building_id, "forecastId", forecasts)


def fetch_forecasts(building_id: str) -> List[Dict[str, Any]]:
    db = get_firestore_client()
    docs = [
        d.to_dict()
        for d in db.collection("forecasts")
        .where(filter=FieldFilter("buildingId", "==", building_id))
        .stream()
    ]
    docs.sort(key=lambda r: _ensure_utc(r.get("timestamp")))
    return docs


def save_anomalies(building_id: str, anomalies: List[Dict[str, Any]]) -> None:
    _replace_collection_for_building("anomalies", building_id, "anomalyId", anomalies)


def fetch_anomalies(building_id: str) -> List[Dict[str, Any]]:
    db = get_firestore_client()
    docs = [
        d.to_dict()
        for d in db.collection("anomalies")
        .where(filter=FieldFilter("buildingId", "==", building_id))
        .stream()
    ]
    docs.sort(key=lambda r: _ensure_utc(r.get("timestamp")), reverse=True)
    return docs


def save_recommendations(building_id: str, recommendations: List[Dict[str, Any]]) -> None:
    _replace_collection_for_building(
        "recommendations", building_id, "recommendationId", recommendations
    )


def fetch_recommendations(building_id: str) -> List[Dict[str, Any]]:
    db = get_firestore_client()
    docs = [
        d.to_dict()
        for d in db.collection("recommendations")
        .where(filter=FieldFilter("buildingId", "==", building_id))
        .stream()
    ]
    docs.sort(key=lambda r: _ensure_utc(r.get("createdAt")), reverse=True)
    return docs


def save_model_metric(building_id: str, metric: Dict[str, Any]) -> None:
    db = get_firestore_client()
    db.collection("model_metrics").document(metric["metricId"]).set(metric)


def fetch_model_metrics(building_id: str) -> List[Dict[str, Any]]:
    db = get_firestore_client()
    docs = [
        d.to_dict()
        for d in db.collection("model_metrics")
        .where(filter=FieldFilter("buildingId", "==", building_id))
        .stream()
    ]
    docs.sort(key=lambda r: _ensure_utc(r.get("evaluationDate")), reverse=True)
    return docs
