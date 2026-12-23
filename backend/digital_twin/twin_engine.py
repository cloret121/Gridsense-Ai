"""Building Energy Digital Twin engine computed from stored Firestore readings."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

import numpy as np
import pandas as pd


def _parse_ts(val: Any) -> datetime:
    if isinstance(val, datetime):
        return val if val.tzinfo is not None else val.replace(tzinfo=timezone.utc)
    parsed = pd.to_datetime(val, utc=True)
    return parsed.to_pydatetime()


def build_digital_twin_representation(
    building: Dict[str, Any],
    readings: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Build a complete digital twin behavior representation from stored building & reading records."""
    base_meta = {
        "buildingId": building.get("buildingId"),
        "buildingName": building.get("buildingName"),
        "buildingType": building.get("buildingType", "Commercial / Academic"),
        "location": building.get("location", "Unspecified"),
        "description": building.get("description", ""),
        "isDemo": bool(building.get("isDemo", False)),
    }

    if not readings:
        return {
            "hasData": False,
            "building": base_meta,
            "summary": {
                "readingCount": 0,
                "totalConsumption": 0.0,
                "averageConsumption": 0.0,
                "peakConsumption": 0.0,
                "peakTimestamp": None,
                "minConsumption": 0.0,
                "unit": "kWh",
                "peakHour": None,
                "trendDirection": "unavailable",
                "trendPercentChange": None,
                "startTimestamp": None,
                "endTimestamp": None,
            },
            "timeSeries": [],
            "dailyPattern": [],
            "hourlyPattern": [],
        }

    rows = [
        {
            "timestamp": _parse_ts(r["timestamp"]),
            "consumption": float(r["electricityConsumption"]),
            "unit": r.get("unit", "kWh"),
        }
        for r in readings
    ]
    df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
    df["date"] = df["timestamp"].dt.strftime("%Y-%m-%d")
    df["hour"] = df["timestamp"].dt.hour

    unit = str(df["unit"].iloc[0])
    total_consumption = round(float(df["consumption"].sum()), 2)
    avg_consumption = round(float(df["consumption"].mean()), 2)
    min_consumption = round(float(df["consumption"].min()), 2)

    peak_idx = int(df["consumption"].idxmax())
    peak_val = round(float(df.loc[peak_idx, "consumption"]), 2)
    peak_ts = df.loc[peak_idx, "timestamp"].isoformat()

    # Daily aggregation
    daily_grp = (
        df.groupby("date", sort=True)["consumption"]
        .agg(["sum", "mean", "max", "count"])
        .reset_index()
    )
    daily_pattern = [
        {
            "date": row["date"],
            "totalConsumption": round(float(row["sum"]), 2),
            "averageConsumption": round(float(row["mean"]), 2),
            "peakConsumption": round(float(row["max"]), 2),
            "readings": int(row["count"]),
        }
        for _, row in daily_grp.iterrows()
    ]

    # Hourly aggregation (0-23)
    hourly_grp = (
        df.groupby("hour", sort=True)["consumption"]
        .agg(["mean", "min", "max", "count"])
        .reset_index()
    )
    hourly_pattern = [
        {
            "hour": int(row["hour"]),
            "hourLabel": f"{int(row['hour']):02d}:00",
            "averageConsumption": round(float(row["mean"]), 2),
            "minConsumption": round(float(row["min"]), 2),
            "peakConsumption": round(float(row["max"]), 2),
            "readings": int(row["count"]),
        }
        for _, row in hourly_grp.iterrows()
    ]

    peak_hour_row = max(hourly_pattern, key=lambda h: h["averageConsumption"])
    peak_hour_label = peak_hour_row["hourLabel"]

    # Chronological trend: compare first half vs second half mean
    if len(df) >= 4:
        mid = len(df) // 2
        first_mean = float(df["consumption"].iloc[:mid].mean())
        second_mean = float(df["consumption"].iloc[mid:].mean())
        if first_mean > 0:
            pct_change = round(((second_mean - first_mean) / first_mean) * 100.0, 2)
        else:
            pct_change = 0.0
        if pct_change > 3.0:
            trend_dir = "increasing"
        elif pct_change < -3.0:
            trend_dir = "decreasing"
        else:
            trend_dir = "stable"
    else:
        pct_change = None
        trend_dir = "insufficient_span"

    time_series = [
        {
            "timestamp": row["timestamp"].isoformat(),
            "consumption": round(float(row["consumption"]), 2),
        }
        for _, row in df.iterrows()
    ]

    return {
        "hasData": True,
        "building": base_meta,
        "summary": {
            "readingCount": int(len(df)),
            "totalConsumption": total_consumption,
            "averageConsumption": avg_consumption,
            "peakConsumption": peak_val,
            "peakTimestamp": peak_ts,
            "minConsumption": min_consumption,
            "unit": unit,
            "peakHour": peak_hour_label,
            "trendDirection": trend_dir,
            "trendPercentChange": pct_change,
            "startTimestamp": df["timestamp"].iloc[0].isoformat(),
            "endTimestamp": df["timestamp"].iloc[-1].isoformat(),
        },
        "timeSeries": time_series,
        "dailyPattern": daily_pattern,
        "hourlyPattern": hourly_pattern,
    }
