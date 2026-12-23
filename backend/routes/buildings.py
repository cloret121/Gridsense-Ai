"""Building management and paginated energy readings endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from backend.auth_middleware import AuthenticatedUser, get_current_user
from backend.services.firestore_service import (
    create_user_building,
    ensure_demo_building_exists,
    fetch_energy_readings,
    get_building_for_user,
    list_accessible_buildings,
)

router = APIRouter(prefix="/buildings", tags=["buildings & readings"])


class CreateBuildingRequest(BaseModel):
    buildingName: str
    buildingType: str = "Commercial / Academic"
    location: str = "Unspecified"
    description: str = ""


def resolve_date_window(
    range_key: Optional[str],
    start: Optional[str],
    end: Optional[str],
) -> tuple[Optional[datetime], Optional[datetime]]:
    if start or end:
        start_dt = (
            datetime.fromisoformat(start.replace("Z", "+00:00"))
            if start
            else None
        )
        end_dt = (
            datetime.fromisoformat(end.replace("Z", "+00:00"))
            if end
            else None
        )
        if start_dt and start_dt.tzinfo is None:
            start_dt = start_dt.replace(tzinfo=timezone.utc)
        if end_dt and end_dt.tzinfo is None:
            end_dt = end_dt.replace(tzinfo=timezone.utc)
        # If end is a plain date YYYY-MM-DD, include entire end day
        if end and len(end.strip()) == 10 and end_dt:
            end_dt = end_dt + timedelta(hours=23, minutes=59, seconds=59)
        return start_dt, end_dt

    if not range_key or range_key.upper() == "ALL":
        return None, None

    now = datetime.now(timezone.utc)
    rk = range_key.upper()
    if rk == "24H":
        return now - timedelta(hours=24), now
    if rk == "7D":
        return now - timedelta(days=7), now
    if rk == "30D":
        return now - timedelta(days=30), now
    return None, None


@router.get("")
def get_buildings(
    include_demo: bool = Query(default=True),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    buildings = list_accessible_buildings(user.uid, include_demo=include_demo)
    return {"buildings": buildings, "count": len(buildings)}


@router.post("")
def create_building(
    payload: CreateBuildingRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    building = create_user_building(
        owner_id=user.uid,
        building_name=payload.buildingName,
        building_type=payload.buildingType,
        location=payload.location,
        description=payload.description,
    )
    return {"building": building}


@router.post("/demo/load")
def load_demo_building(
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    """Ensure GridSense Demo Building exists in Firestore and return its metadata."""
    building = ensure_demo_building_exists()
    return {"building": building, "isDemo": True}


@router.get("/{building_id}/readings")
def get_readings(
    building_id: str,
    range_key: Optional[str] = Query(default="ALL", alias="range"),
    start: Optional[str] = Query(default=None),
    end: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    descending: bool = Query(default=True),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    get_building_for_user(building_id, user.uid, require_owner=False)
    start_dt, end_dt = resolve_date_window(range_key, start, end)
    readings, total_count = fetch_energy_readings(
        building_id=building_id,
        start_dt=start_dt,
        end_dt=end_dt,
        limit=limit,
        offset=offset,
        descending=descending,
    )
    return {
        "buildingId": building_id,
        "readings": readings,
        "totalCount": total_count,
        "limit": limit,
        "offset": offset,
    }
