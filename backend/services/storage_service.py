"""Firebase Storage service for archiving uploaded raw CSV datasets."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from backend.firebase_config import get_storage_bucket


def upload_csv_to_storage(
    user_id: str,
    building_id: str,
    filename: str,
    file_bytes: bytes,
) -> Optional[str]:
    """Upload raw CSV dataset to Firebase Storage under uploads/{user_id}/{building_id}/."""
    safe_name = Path(filename or "dataset.csv").name.replace(" ", "_")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    object_path = f"uploads/{user_id}/{building_id}/{stamp}_{safe_name}"

    try:
        bucket = get_storage_bucket()
        blob = bucket.blob(object_path)
        blob.upload_from_string(file_bytes, content_type="text/csv")
        return object_path
    except Exception as exc:
        # Log warning but do not block Firestore ingestion if Storage bucket is unconfigured locally
        print(f"[storage] Warning: skipped Storage archival ({exc})")
        return None
