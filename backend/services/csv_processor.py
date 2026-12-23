"""CSV validation, cleaning, and preprocessing pipeline using Pandas & NumPy."""

from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ("timestamp", "electricity_consumption")


@dataclass
class CsvProcessingResult:
    valid: bool
    errors: List[str]
    warnings: List[str]
    total_rows: int
    valid_rows: int
    missing_values_removed: int
    duplicates_removed: int
    negative_or_invalid_removed: int
    preview_rows: List[Dict[str, Any]]
    cleaned_records: List[Dict[str, Any]]
    min_timestamp: Optional[str]
    max_timestamp: Optional[str]


def parse_and_clean_csv(
    file_bytes: bytes,
    building_id: str,
    unit: str = "kWh",
    source: str = "csv_upload",
    max_preview_rows: int = 25,
) -> CsvProcessingResult:
    """Validate, clean, and convert uploaded CSV bytes into normalized reading records."""
    errors: List[str] = []
    warnings: List[str] = []

    if not file_bytes or not file_bytes.strip():
        return CsvProcessingResult(
            valid=False,
            errors=["Uploaded CSV file is empty."],
            warnings=[],
            total_rows=0,
            valid_rows=0,
            missing_values_removed=0,
            duplicates_removed=0,
            negative_or_invalid_removed=0,
            preview_rows=[],
            cleaned_records=[],
            min_timestamp=None,
            max_timestamp=None,
        )

    text_content: Optional[str] = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text_content = file_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if text_content is None:
        return CsvProcessingResult(
            valid=False,
            errors=["Unable to decode file as UTF-8 or Latin-1 text CSV."],
            warnings=[],
            total_rows=0,
            valid_rows=0,
            missing_values_removed=0,
            duplicates_removed=0,
            negative_or_invalid_removed=0,
            preview_rows=[],
            cleaned_records=[],
            min_timestamp=None,
            max_timestamp=None,
        )

    try:
        df = pd.read_csv(io.StringIO(text_content))
    except Exception as exc:
        return CsvProcessingResult(
            valid=False,
            errors=[f"Failed to parse CSV structure: {exc}"],
            warnings=[],
            total_rows=0,
            valid_rows=0,
            missing_values_removed=0,
            duplicates_removed=0,
            negative_or_invalid_removed=0,
            preview_rows=[],
            cleaned_records=[],
            min_timestamp=None,
            max_timestamp=None,
        )

    # Normalize header whitespace/casing for comparison while checking required columns
    normalized_cols = {str(col).strip().lower(): col for col in df.columns}
    missing_cols = [req for req in REQUIRED_COLUMNS if req not in normalized_cols]
    if missing_cols:
        found = [str(c) for c in df.columns]
        return CsvProcessingResult(
            valid=False,
            errors=[
                f"Missing required column(s): {', '.join(missing_cols)}. "
                f"Expected: timestamp, electricity_consumption. Found: {', '.join(found) or 'none'}."
            ],
            warnings=[],
            total_rows=len(df),
            valid_rows=0,
            missing_values_removed=0,
            duplicates_removed=0,
            negative_or_invalid_removed=0,
            preview_rows=[],
            cleaned_records=[],
            min_timestamp=None,
            max_timestamp=None,
        )

    ts_col = normalized_cols["timestamp"]
    val_col = normalized_cols["electricity_consumption"]
    total_rows = len(df)

    if total_rows == 0:
        return CsvProcessingResult(
            valid=False,
            errors=["CSV contains headers but zero data rows."],
            warnings=[],
            total_rows=0,
            valid_rows=0,
            missing_values_removed=0,
            duplicates_removed=0,
            negative_or_invalid_removed=0,
            preview_rows=[],
            cleaned_records=[],
            min_timestamp=None,
            max_timestamp=None,
        )

    work = df[[ts_col, val_col]].copy()
    work.columns = ["timestamp_raw", "consumption_raw"]

    # 1. Identify missing values (null or blank strings)
    work["timestamp_str"] = work["timestamp_raw"].astype(str).str.strip()
    is_missing_ts = work["timestamp_raw"].isna() | (work["timestamp_str"] == "") | (
        work["timestamp_str"].str.lower() == "nan"
    )
    is_missing_val = work["consumption_raw"].isna() | (
        work["consumption_raw"].astype(str).str.strip() == ""
    )
    missing_mask = is_missing_ts | is_missing_val
    missing_values_removed = int(missing_mask.sum())
    work = work.loc[~missing_mask].copy()

    # 2. Parse timestamps and numeric consumption values
    work["timestamp"] = pd.to_datetime(work["timestamp_str"], utc=True, errors="coerce")
    work["electricity_consumption"] = pd.to_numeric(
        work["consumption_raw"], errors="coerce"
    )

    invalid_parse_mask = work["timestamp"].isna() | work["electricity_consumption"].isna()
    invalid_finite_mask = ~np.isfinite(
        work["electricity_consumption"].fillna(0.0).to_numpy()
    )
    negative_mask = work["electricity_consumption"].fillna(0.0) < 0

    bad_value_mask = invalid_parse_mask | invalid_finite_mask | negative_mask
    negative_or_invalid_removed = int(bad_value_mask.sum())
    work = work.loc[~bad_value_mask].copy()

    # 3. Sort chronologically and remove duplicate timestamps
    work = work.sort_values("timestamp", ascending=True)
    before_dedup = len(work)
    work = work.drop_duplicates(subset=["timestamp"], keep="first")
    duplicates_removed = int(before_dedup - len(work))

    if missing_values_removed > 0:
        warnings.append(f"Removed {missing_values_removed} row(s) with missing values.")
    if negative_or_invalid_removed > 0:
        warnings.append(
            f"Removed {negative_or_invalid_removed} row(s) with negative, non-numeric, or invalid timestamps/consumption."
        )
    if duplicates_removed > 0:
        warnings.append(f"Removed {duplicates_removed} duplicate timestamp row(s).")

    valid_rows = len(work)
    if valid_rows == 0:
        errors.append(
            "No valid electricity consumption rows remained after validation and cleaning."
        )
        return CsvProcessingResult(
            valid=False,
            errors=errors,
            warnings=warnings,
            total_rows=total_rows,
            valid_rows=0,
            missing_values_removed=missing_values_removed,
            duplicates_removed=duplicates_removed,
            negative_or_invalid_removed=negative_or_invalid_removed,
            preview_rows=[],
            cleaned_records=[],
            min_timestamp=None,
            max_timestamp=None,
        )

    now = datetime.now(timezone.utc)
    cleaned_records: List[Dict[str, Any]] = []
    for row in work.itertuples(index=False):
        ts_dt: datetime = row.timestamp.to_pydatetime()
        val = round(float(row.electricity_consumption), 4)
        ts_slug = ts_dt.strftime("%Y%m%dT%H%M%SZ")
        cleaned_records.append(
            {
                "readingId": f"{building_id}_{ts_slug}",
                "buildingId": building_id,
                "timestamp": ts_dt,
                "electricityConsumption": val,
                "unit": unit,
                "source": source,
                "createdAt": now,
            }
        )

    preview_rows = [
        {
            "timestamp": rec["timestamp"].isoformat(),
            "electricity_consumption": rec["electricityConsumption"],
            "unit": rec["unit"],
        }
        for rec in cleaned_records[:max_preview_rows]
    ]

    return CsvProcessingResult(
        valid=True,
        errors=[],
        warnings=warnings,
        total_rows=total_rows,
        valid_rows=valid_rows,
        missing_values_removed=missing_values_removed,
        duplicates_removed=duplicates_removed,
        negative_or_invalid_removed=negative_or_invalid_removed,
        preview_rows=preview_rows,
        cleaned_records=cleaned_records,
        min_timestamp=cleaned_records[0]["timestamp"].isoformat(),
        max_timestamp=cleaned_records[-1]["timestamp"].isoformat(),
    )
