"""Health check and authenticated user access endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from backend.auth_middleware import AuthenticatedUser, get_current_user
from backend.firebase_config import check_firebase_status
from backend.services.firestore_service import get_building_for_user, upsert_user_profile

router = APIRouter(tags=["health & auth"])


@router.get("/health")
def health_check() -> dict:
    configured, detail = check_firebase_status()
    return {
        "status": "ok",
        "service": "GridSense AI Backend",
        "firebaseConfigured": configured,
        "firebaseDetail": detail,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/auth/me")
def get_me(user: AuthenticatedUser = Depends(get_current_user)) -> dict:
    """Validate Firebase ID token and synchronize user profile in Firestore."""
    profile = upsert_user_profile(user.uid, user.name, user.email)
    return {"authenticated": True, "user": profile}


@router.get("/buildings/{building_id}/access")
def validate_building_access(
    building_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    """Verify whether the authenticated user has read/write access to a building."""
    building = get_building_for_user(building_id, user.uid, require_owner=False)
    is_owner = (building.get("ownerId") == user.uid) and not bool(building.get("isDemo", False))
    return {
        "hasAccess": True,
        "canWrite": is_owner,
        "isDemo": bool(building.get("isDemo", False)),
        "buildingId": building_id,
    }
