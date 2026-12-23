"""Deterministic demonstration building and energy reading generator for GridSense AI."""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

DEMO_BUILDING_ID = "gridsense-demo-building"
DEMO_BUILDING_NAME = "GridSense Demo Building"


def build_demo_building_doc(created_at: datetime | None = None) -> Dict[str, Any]:
    """Return metadata document for the GridSense Demo Building."""
    now = created_at or datetime.now(timezone.utc)
    return {
        "buildingId": DEMO_BUILDING_ID,
        "ownerId": "system-demo",
        "buildingName": DEMO_BUILDING_NAME,
        "buildingType": "Engineering Research & Academic Facility (DEMO DATA)",
        "location": "Demonstration Campus",
        "description": (
            "DEMO DATA: 30-day hourly demonstration electricity consumption profile "
            "for GridSense Demo Building. Stored in Firestore for platform evaluation; "
            "not live IoT meter telemetry."
        ),
        "createdAt": now,
        "isDemo": True,
    }


def generate_demo_readings(
    days: int = 30,
    end_time: datetime | None = None,
) -> List[Dict[str, Any]]:
    """Generate deterministic hourly readings over `days` days with realistic diurnal and weekend cycles."""
    anchor = (end_time or datetime.now(timezone.utc)).replace(
        minute=0, second=0, microsecond=0, tzinfo=timezone.utc
    )
    total_hours = days * 24
    start_time = anchor - timedelta(hours=total_hours - 1)
    created_at = datetime.now(timezone.utc)

    readings: List[Dict[str, Any]] = []
    for idx in range(total_hours):
        ts = start_time + timedelta(hours=idx)
        hour = ts.hour
        weekday = ts.weekday()  # 0=Mon .. 6=Sun
        is_weekend = weekday >= 5

        # Smooth diurnal load curve (baseload ~120 kWh overnight, peak ~320 kWh midday)
        daytime_factor = math.exp(-((hour - 13.5) ** 2) / (2 * 4.2**2))
        morning_ramp = 0.22 * math.exp(-((hour - 8.5) ** 2) / (2 * 1.5**2))
        evening_tail = 0.14 * math.exp(-((hour - 19.0) ** 2) / (2 * 2.0**2))

        base_kw = 115.0 + 195.0 * (daytime_factor + morning_ramp + evening_tail)
        if is_weekend:
            base_kw = 105.0 + (base_kw - 115.0) * 0.42

        # Deterministic slight multi-day weather/occupancy modulation
        wave = 12.0 * math.sin(idx * 2 * math.pi / (24 * 7)) + 6.0 * math.cos(idx * 0.37)
        consumption = base_kw + wave

        # Inject a few realistic anomalous events for detection & optimization demos
        if idx == total_hours - 90:  # ~3.75 days ago overnight spike
            consumption += 145.0
        elif idx == total_hours - 42:  # ~1.75 days ago afternoon surge
            consumption += 135.0
        elif idx == total_hours - 160:  # ~6.6 days ago unexpected load excursion
            consumption += 125.0
        elif idx == total_hours - 240:  # 10 days ago sudden drop
            consumption = max(22.0, consumption * 0.25)

        consumption = round(max(15.0, consumption), 2)
        ts_slug = ts.strftime("%Y%m%dT%H%M%SZ")
        reading_id = f"{DEMO_BUILDING_ID}_{ts_slug}"

        readings.append(
            {
                "readingId": reading_id,
                "buildingId": DEMO_BUILDING_ID,
                "timestamp": ts,
                "electricityConsumption": consumption,
                "unit": "kWh",
                "source": "demo_seed",
                "createdAt": created_at,
            }
        )

    return readings
