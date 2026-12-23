"""Electricity demand forecasting with chronological split and persistence baseline."""

from __future__ import annotations

import math
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

MIN_FORECAST_READINGS = 24
MODEL_NAME = "RandomForestRegressor (Time + Lag Features)"
BASELINE_NAME = "Persistence Baseline (t-1)"


def _build_feature_row(ts: datetime, lag_1: float, lag_2: float, lag_3: float, roll_mean_3: float) -> List[float]:
    hour = ts.hour + ts.minute / 60.0
    dow = ts.weekday()
    return [
        math.sin(2 * math.pi * hour / 24.0),
        math.cos(2 * math.pi * hour / 24.0),
        math.sin(2 * math.pi * dow / 7.0),
        math.cos(2 * math.pi * dow / 7.0),
        1.0 if dow >= 5 else 0.0,
        lag_1,
        lag_2,
        lag_3,
        roll_mean_3,
    ]


def generate_demand_forecast(
    building_id: str,
    readings: List[Dict[str, Any]],
    horizon_steps: int = 24,
) -> Dict[str, Any]:
    """Train a Scikit-learn forecaster chronologically, evaluate against persistence, and forecast forward."""
    if len(readings) < MIN_FORECAST_READINGS:
        return {
            "sufficientData": False,
            "message": (
                f"Insufficient historical data for reliable forecasting: found {len(readings)} "
                f"reading(s), but at least {MIN_FORECAST_READINGS} chronological readings are required."
            ),
            "buildingId": building_id,
            "forecasts": [],
            "metrics": None,
        }

    df = pd.DataFrame(
        [
            {
                "timestamp": pd.to_datetime(r["timestamp"], utc=True),
                "y": float(r["electricityConsumption"]),
            }
            for r in readings
        ]
    ).sort_values("timestamp").reset_index(drop=True)

    # Infer cadence from median time delta (fallback 1 hour)
    deltas = df["timestamp"].diff().dropna()
    if not deltas.empty:
        median_delta = deltas.median()
        if median_delta <= pd.Timedelta(0):
            median_delta = pd.Timedelta(hours=1)
    else:
        median_delta = pd.Timedelta(hours=1)

    step_delta = median_delta.to_pytimedelta()

    # Build supervised lag & time-feature matrix
    df["lag_1"] = df["y"].shift(1)
    df["lag_2"] = df["y"].shift(2)
    df["lag_3"] = df["y"].shift(3)
    df["roll_mean_3"] = df["y"].shift(1).rolling(window=3).mean()
    supervised = df.dropna().reset_index(drop=True)

    if len(supervised) < 12:
        return {
            "sufficientData": False,
            "message": (
                "Insufficient sequential readings after lag feature construction "
                "to perform a chronological train/test evaluation."
            ),
            "buildingId": building_id,
            "forecasts": [],
            "metrics": None,
        }

    X = np.array(
        [
            _build_feature_row(
                row.timestamp.to_pydatetime(),
                float(row.lag_1),
                float(row.lag_2),
                float(row.lag_3),
                float(row.roll_mean_3),
            )
            for row in supervised.itertuples(index=False)
        ]
    )
    y = supervised["y"].to_numpy(dtype=float)
    baseline_preds_all = supervised["lag_1"].to_numpy(dtype=float)

    # Strict chronological split (80% train, 20% test — never random!)
    split_idx = max(8, int(len(supervised) * 0.8))
    if split_idx >= len(supervised):
        split_idx = len(supervised) - 2

    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]
    y_base_test = baseline_preds_all[split_idx:]

    model = RandomForestRegressor(
        n_estimators=120,
        max_depth=10,
        min_samples_leaf=2,
        random_state=42,
    )
    model.fit(X_train, y_train)
    y_pred_test = model.predict(X_test)

    mae = round(float(mean_absolute_error(y_test, y_pred_test)), 4)
    rmse = round(float(root_mean_squared_error(y_test, y_pred_test)), 4)
    base_mae = round(float(mean_absolute_error(y_test, y_base_test)), 4)
    base_rmse = round(float(root_mean_squared_error(y_test, y_base_test)), 4)

    # Refit on all available supervised samples before projecting future horizon
    model.fit(X, y)

    history_tail = list(df["y"].iloc[-3:].astype(float))
    last_ts = df["timestamp"].iloc[-1].to_pydatetime()
    now = datetime.now(timezone.utc)

    forecasts: List[Dict[str, Any]] = []
    for step in range(1, horizon_steps + 1):
        next_ts = last_ts + step * step_delta
        lag_1, lag_2, lag_3 = history_tail[-1], history_tail[-2], history_tail[-3]
        roll_mean_3 = (lag_1 + lag_2 + lag_3) / 3.0
        feat = np.array([_build_feature_row(next_ts, lag_1, lag_2, lag_3, roll_mean_3)])
        pred = round(max(0.0, float(model.predict(feat)[0])), 2)

        ts_slug = next_ts.strftime("%Y%m%dT%H%M%SZ")
        forecasts.append(
            {
                "forecastId": f"{building_id}_fc_{ts_slug}",
                "buildingId": building_id,
                "timestamp": next_ts,
                "predictedConsumption": pred,
                "modelName": MODEL_NAME,
                "createdAt": now,
            }
        )
        history_tail.append(pred)

    metric_record = {
        "metricId": f"{building_id}_metric_{uuid.uuid4().hex[:8]}",
        "buildingId": building_id,
        "modelName": MODEL_NAME,
        "mae": mae,
        "rmse": rmse,
        "baselineModel": BASELINE_NAME,
        "baselineMae": base_mae,
        "baselineRmse": base_rmse,
        "trainCount": int(len(X_train)),
        "testCount": int(len(X_test)),
        "evaluationDate": now,
    }

    return {
        "sufficientData": True,
        "message": (
            f"Forecast generated for next {horizon_steps} steps using chronological "
            f"{len(X_train)}/{len(X_test)} train/test split."
        ),
        "buildingId": building_id,
        "forecasts": forecasts,
        "metrics": metric_record,
    }
