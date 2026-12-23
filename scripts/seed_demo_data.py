"""Idempotent Firestore seeding script for GridSense Demo Building.

Usage:
    python scripts/seed_demo_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.firebase_config import check_firebase_status, get_firestore_client
from backend.services.demo_data import (
    DEMO_BUILDING_ID,
    build_demo_building_doc,
    generate_demo_readings,
)


def seed_demo_building(days: int = 30, batch_size: int = 400) -> dict:
    """Insert GridSense Demo Building and historical readings idempotently."""
    db = get_firestore_client()

    building_ref = db.collection("buildings").document(DEMO_BUILDING_ID)
    existing_building = building_ref.get()

    if existing_building.exists:
        building_doc = existing_building.to_dict()
        print(f"[seed] Demo building '{DEMO_BUILDING_ID}' already exists; preserving record.")
    else:
        building_doc = build_demo_building_doc()
        building_ref.set(building_doc)
        print(f"[seed] Created demo building '{DEMO_BUILDING_ID}'.")

    # Check existing reading count for this building to keep seeding idempotent
    existing_readings = list(
        db.collection("energy_readings")
        .where("buildingId", "==", DEMO_BUILDING_ID)
        .limit(1)
        .stream()
    )

    if existing_readings:
        print(
            f"[seed] Demo readings already present for '{DEMO_BUILDING_ID}'. "
            "Skipping duplicate insertion."
        )
        return {
            "buildingId": DEMO_BUILDING_ID,
            "seededBuilding": not existing_building.exists,
            "seededReadings": 0,
            "skipped": True,
        }

    readings = generate_demo_readings(days=days)
    total_written = 0
    for start in range(0, len(readings), batch_size):
        chunk = readings[start : start + batch_size]
        batch = db.batch()
        for item in chunk:
            doc_ref = db.collection("energy_readings").document(item["readingId"])
            batch.set(doc_ref, item, merge=True)
        batch.commit()
        total_written += len(chunk)

    print(f"[seed] Successfully wrote {total_written} demo readings in Firestore batches.")
    return {
        "buildingId": DEMO_BUILDING_ID,
        "seededBuilding": not existing_building.exists,
        "seededReadings": total_written,
        "skipped": False,
    }


if __name__ == "__main__":
    ok, msg = check_firebase_status()
    if not ok:
        print(f"[seed] ERROR: {msg}")
        sys.exit(1)
    result = seed_demo_building()
    print(f"[seed] Summary: {result}")
