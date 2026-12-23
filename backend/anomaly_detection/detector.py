"""Consumption anomaly detection combining Isolation Forest and hourly statistical baseline."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

MIN_ANOMALY_READINGS = 12


def detect_consumption_anomalies(
    building_id: str,
    readings: List[Dict[str, Any]],
    contamination: float = 0.05,
) -> Dict[str, Any]:
    """Identify unusual electricity consumption patterns with transparent explanations."""
    if len(readings) < MIN_ANOMALY_READINGS:
        return {
            "sufficientData": False,
            "message": (
                f"At least {MIN_ANOMALY_READINGS} readings are needed for anomaly detection "
                f"(currently {len(readings)})."
            ),
            "anomalies": [],
            "disclaimer": (
                "An anomaly indicates an unusual statistical or model pattern and is not "
                "automatic proof of electricity wastage or equipment failure."
            ),
        }

    df = pd.DataFrame(
        [
            {
                "timestamp": pd.to_datetime(r["timestamp"], utc=True),
                "consumption": float(r["electricityConsumption"]),
            }
            for r in readings
        ]
    ).sort_values("timestamp").reset_index(drop=True)

    df["hour"] = df["timestamp"].dt.hour
    df["dow"] = df["timestamp"].dt.weekday

    # Hourly baseline statistics
    hourly_stats = df.groupby("hour")["consumption"].agg(["mean", "std"]).reset_index()
    hourly_stats["std"] = hourly_stats["std"].fillna(0.0)
    df = df.merge(hourly_stats, on="hour", how="left", suffixes=("", "_hr"))

    global_std = float(df["consumption"].std()) or 1.0
    effective_std = np.where(df["std"] > 1e-3, df["std"], global_std)
    df["z_score"] = (df["consumption"] - df["mean"]) / effective_std

    features = df[["consumption", "hour", "dow", "z_score"]].to_numpy(dtype=float)

    iso = IsolationForest(
        contamination=min(max(contamination, 0.01), 0.2),
        random_state=42,
    )
    preds = iso.fit_predict(features)
    # Negate decision_function so higher score => more anomalous
    raw_scores = -iso.decision_function(features)

    # Require both Isolation Forest isolation and meaningful hourly z-score deviation,
    # or a strong statistical excursion (|z| >= 2.5) to avoid noisy false positives.
    is_flagged = ((preds == -1) & (df["z_score"].abs() >= 1.8)) | (
        df["z_score"].abs() >= 2.5
    )

    now = datetime.now(timezone.utc)
    anomalies: List[Dict[str, Any]] = []

    for idx, flagged in enumerate(is_flagged):
        if not flagged:
            continue

        row = df.iloc[idx]
        ts = row["timestamp"].to_pydatetime()
        obs = round(float(row["consumption"]), 2)
        hr_mean = round(float(row["mean"]), 2)
        z_val = round(float(row["z_score"]), 2)
        score = round(float(raw_scores[idx]), 4)
        diff = round(obs - hr_mean, 2)

        abs_z = abs(z_val)
        if abs_z >= 3.0 or score >= 0.12:
            severity = "high"
        elif abs_z >= 2.0 or score >= 0.04:
            severity = "medium"
        else:
            severity = "low"

        direction = "above" if diff >= 0 else "below"
        explanation = (
            f"Observed {obs} kWh at {ts.strftime('%Y-%m-%d %H:%M UTC')} is {abs(diff):.2f} kWh "
            f"{direction} the typical {int(row['hour']):02d}:00 baseline ({hr_mean} kWh, "
            f"z-score {z_val:+.2f}) and was flagged by Isolation Forest. "
            "Note: This indicates an unusual pattern rather than confirmed equipment failure."
        )

        ts_slug = ts.strftime("%Y%m%dT%H%M%SZ")
        anomalies.append(
            {
                "anomalyId": f"{building_id}_anom_{ts_slug}",
                "buildingId": building_id,
                "timestamp": ts,
                "observedConsumption": obs,
                "anomalyScore": score,
                "severity": severity,
                "explanation": explanation,
                "createdAt": now,
            }
        )

    anomalies.sort(key=lambda a: a["timestamp"], reverse=True)
    return {
        "sufficientData": True,
        "message": f"Analyzed {len(df)} readings and flagged {len(anomalies)} unusual consumption point(s).",
        "anomalies": anomalies,
        "disclaimer": (
            "An anomaly indicates an unusual statistical or model pattern and is not "
            "automatic proof of electricity wastage or equipment failure."
        ),
    }
