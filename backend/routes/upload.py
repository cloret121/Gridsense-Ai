"""CSV preview, validation, cleaning, Storage archival, and Firestore batch ingestion endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from backend.auth_middleware import AuthenticatedUser, get_current_user
from backend.services.csv_processor import parse_and_clean_csv
from backend.services.firestore_service import (
    create_user_building,
    get_building_for_user,
    save_energy_readings_batch,
)
from backend.services.storage_service import upload_csv_to_storage

router = APIRouter(prefix="/upload", tags=["csv upload"])


@router.post("/preview")
async def preview_csv(
    file: UploadFile = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    """Validate and preview an uploaded electricity consumption CSV without persisting."""
    content = await file.read()
    result = parse_and_clean_csv(content, building_id="preview")
    return {
        "valid": result.valid,
        "errors": result.errors,
        "warnings": result.warnings,
        "totalRows": result.total_rows,
        "validRows": result.valid_rows,
        "missingValuesRemoved": result.missing_values_removed,
        "duplicatesRemoved": result.duplicates_removed,
        "negativeOrInvalidRemoved": result.negative_or_invalid_removed,
        "previewRows": result.preview_rows,
        "minTimestamp": result.min_timestamp,
        "maxTimestamp": result.max_timestamp,
    }


@router.post("/csv")
async def upload_csv(
    file: UploadFile = File(...),
    buildingName: str = Form(...),
    buildingType: str = Form("Commercial / Academic"),
    location: str = Form("Unspecified"),
    description: str = Form(""),
    buildingId: Optional[str] = Form(None),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    """Validate, clean, store CSV in Storage, and write energy readings to Firestore in batches."""
    if not buildingName.strip() and not buildingId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a buildingName or select an existing building.",
        )

    content = await file.read()

    if buildingId:
        building = get_building_for_user(buildingId, user.uid, require_owner=True)
        target_building_id = building["buildingId"]
    else:
        # Validate CSV first so we do not create an empty building when CSV is invalid
        precheck = parse_and_clean_csv(content, building_id="precheck")
        if not precheck.valid:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "message": "CSV validation failed.",
                    "errors": precheck.errors,
                    "warnings": precheck.warnings,
                },
            )
        building = create_user_building(
            owner_id=user.uid,
            building_name=buildingName,
            building_type=buildingType,
            location=location,
            description=description,
        )
        target_building_id = building["buildingId"]

    result = parse_and_clean_csv(content, building_id=target_building_id)
    if not result.valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "CSV validation failed.",
                "errors": result.errors,
                "warnings": result.warnings,
            },
        )

    saved_count = save_energy_readings_batch(target_building_id, result.cleaned_records)
    storage_path = upload_csv_to_storage(
        user_id=user.uid,
        building_id=target_building_id,
        filename=file.filename or "dataset.csv",
        file_bytes=content,
    )

    return {
        "valid": True,
        "errors": result.errors,
        "warnings": result.warnings,
        "totalRows": result.total_rows,
        "validRows": result.valid_rows,
        "missingValuesRemoved": result.missing_values_removed,
        "duplicatesRemoved": result.duplicates_removed,
        "negativeOrInvalidRemoved": result.negative_or_invalid_removed,
        "previewRows": result.preview_rows,
        "minTimestamp": result.min_timestamp,
        "maxTimestamp": result.max_timestamp,
        "building": building,
        "savedCount": saved_count,
        "storagePath": storage_path,
    }
