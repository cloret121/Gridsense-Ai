"""Digital Twin, Forecasting, Anomaly Detection, Optimization, and Metrics API routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query

from backend.anomaly_detection.detector import detect_consumption_anomalies
from backend.auth_middleware import AuthenticatedUser, get_current_user
from backend.digital_twin.twin_engine import build_digital_twin_representation
from backend.forecasting.forecast_engine import generate_demand_forecast
from backend.optimization.engine import generate_recommendations
from backend.routes.buildings import resolve_date_window
from backend.services.firestore_service import (
    fetch_anomalies,
    fetch_energy_readings,
    fetch_forecasts,
    fetch_model_metrics,
    fetch_recommendations,
    get_building_for_user,
    save_anomalies,
    save_forecasts,
    save_model_metric,
    save_recommendations,
)

router = APIRouter(prefix="/buildings/{building_id}", tags=["analytics & ml"])


@router.get("/dashboard")
def get_dashboard_bundle(
    building_id: str,
    range_key: Optional[str] = Query(default="7D", alias="range"),
    start: Optional[str] = Query(default=None),
    end: Optional[str] = Query(default=None),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    """Return Digital Twin stats/charts + stored forecasts, anomalies, recommendations, and metrics."""
    building = get_building_for_user(building_id, user.uid, require_owner=False)
    start_dt, end_dt = resolve_date_window(range_key, start, end)
    readings, _ = fetch_energy_readings(
        building_id=building_id,
        start_dt=start_dt,
        end_dt=end_dt,
        descending=False,
    )
    # If the chosen relative window (e.g. 7D from today) has 0 rows because an uploaded CSV is older,
    # also include available span info so the frontend knows total stored readings exist.
    _, total_all_readings = fetch_energy_readings(building_id=building_id, limit=1)

    twin = build_digital_twin_representation(building, readings)
    forecasts = fetch_forecasts(building_id)
    anomalies = fetch_anomalies(building_id)
    recommendations = fetch_recommendations(building_id)
    metrics = fetch_model_metrics(building_id)

    return {
        "building": twin["building"],
        "hasData": twin["hasData"],
        "totalStoredReadings": total_all_readings,
        "summary": twin["summary"],
        "timeSeries": twin["timeSeries"],
        "dailyPattern": twin["dailyPattern"],
        "hourlyPattern": twin["hourlyPattern"],
        "forecasts": forecasts,
        "anomalies": anomalies,
        "recommendations": recommendations,
        "metrics": metrics,
    }


@router.get("/digital-twin")
def get_digital_twin(
    building_id: str,
    range_key: Optional[str] = Query(default="ALL", alias="range"),
    start: Optional[str] = Query(default=None),
    end: Optional[str] = Query(default=None),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    building = get_building_for_user(building_id, user.uid, require_owner=False)
    start_dt, end_dt = resolve_date_window(range_key, start, end)
    readings, _ = fetch_energy_readings(
        building_id=building_id,
        start_dt=start_dt,
        end_dt=end_dt,
        descending=False,
    )
    return build_digital_twin_representation(building, readings)


@router.post("/forecast")
def run_forecast(
    building_id: str,
    horizon: int = Query(default=24, ge=1, le=168),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    get_building_for_user(building_id, user.uid, require_owner=False)
    readings, _ = fetch_energy_readings(building_id=building_id, descending=False)
    result = generate_demand_forecast(building_id, readings, horizon_steps=horizon)

    if result["sufficientData"]:
        save_forecasts(building_id, result["forecasts"])
        if result["metrics"]:
            save_model_metric(building_id, result["metrics"])

    return result


@router.get("/forecasts")
def list_forecasts(
    building_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    get_building_for_user(building_id, user.uid, require_owner=False)
    forecasts = fetch_forecasts(building_id)
    return {"buildingId": building_id, "forecasts": forecasts}


@router.post("/anomalies/detect")
def run_anomaly_detection(
    building_id: str,
    contamination: float = Query(default=0.05, ge=0.01, le=0.2),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    get_building_for_user(building_id, user.uid, require_owner=False)
    readings, _ = fetch_energy_readings(building_id=building_id, descending=False)
    result = detect_consumption_anomalies(
        building_id, readings, contamination=contamination
    )
    if result["sufficientData"]:
        save_anomalies(building_id, result["anomalies"])
    return result


@router.get("/anomalies")
def list_anomalies(
    building_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    get_building_for_user(building_id, user.uid, require_owner=False)
    anomalies = fetch_anomalies(building_id)
    return {"buildingId": building_id, "anomalies": anomalies}


@router.post("/recommendations/generate")
def run_recommendations(
    building_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    get_building_for_user(building_id, user.uid, require_owner=False)
    readings, _ = fetch_energy_readings(building_id=building_id, descending=False)
    anomalies = fetch_anomalies(building_id)
    recs = generate_recommendations(building_id, readings, anomalies=anomalies)
    save_recommendations(building_id, recs)
    return {"buildingId": building_id, "recommendations": recs, "count": len(recs)}


@router.get("/recommendations")
def list_recommendations(
    building_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    get_building_for_user(building_id, user.uid, require_owner=False)
    recs = fetch_recommendations(building_id)
    return {"buildingId": building_id, "recommendations": recs}


@router.get("/metrics")
def list_model_metrics(
    building_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    get_building_for_user(building_id, user.uid, require_owner=False)
    metrics = fetch_model_metrics(building_id)
    return {"buildingId": building_id, "metrics": metrics}
