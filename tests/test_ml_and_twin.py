"""Unit tests for Demo Data, Digital Twin, Forecasting, Anomaly Detection, and Optimization."""

from backend.anomaly_detection.detector import detect_consumption_anomalies
from backend.digital_twin.twin_engine import build_digital_twin_representation
from backend.forecasting.forecast_engine import generate_demand_forecast
from backend.optimization.engine import generate_recommendations
from backend.services.demo_data import build_demo_building_doc, generate_demo_readings


def test_digital_twin_empty_and_populated():
    building = build_demo_building_doc()
    empty_twin = build_digital_twin_representation(building, [])
    assert empty_twin["hasData"] is False
    assert empty_twin["summary"]["readingCount"] == 0
    assert empty_twin["summary"]["totalConsumption"] == 0.0

    readings = generate_demo_readings(days=10)
    twin = build_digital_twin_representation(building, readings)
    assert twin["hasData"] is True
    assert twin["summary"]["readingCount"] == 240
    assert twin["summary"]["peakConsumption"] >= twin["summary"]["averageConsumption"]
    assert len(twin["dailyPattern"]) >= 10
    assert len(twin["hourlyPattern"]) == 24


def test_forecasting_insufficient_and_sufficient_data():
    small_readings = generate_demo_readings(days=1)[:10]
    insufficient = generate_demand_forecast("bld-1", small_readings, horizon_steps=12)
    assert insufficient["sufficientData"] is False
    assert "Insufficient historical data" in insufficient["message"]

    readings = generate_demo_readings(days=10)
    res = generate_demand_forecast("bld-1", readings, horizon_steps=24)
    assert res["sufficientData"] is True
    assert len(res["forecasts"]) == 24
    metrics = res["metrics"]
    assert metrics is not None
    assert metrics["mae"] >= 0.0
    assert metrics["rmse"] >= 0.0
    assert metrics["baselineMae"] >= 0.0
    assert metrics["trainCount"] > metrics["testCount"]


def test_anomaly_detection_and_recommendations():
    readings = generate_demo_readings(days=30)
    anom_res = detect_consumption_anomalies("gridsense-demo-building", readings)
    assert anom_res["sufficientData"] is True
    assert len(anom_res["anomalies"]) >= 1
    first = anom_res["anomalies"][0]
    assert first["severity"] in {"low", "medium", "high"}
    assert "unusual pattern rather than confirmed equipment failure" in first["explanation"]

    recs = generate_recommendations(
        "gridsense-demo-building",
        readings,
        anomalies=anom_res["anomalies"],
    )
    assert len(recs) >= 2
    for rec in recs:
        assert rec["title"]
        assert rec["supportingObservation"]
        assert rec["suggestedAction"]
        assert rec["estimatedImpact"]
