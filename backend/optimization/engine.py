"""Rule-based energy-saving recommendation engine with transparent calculations."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

import pandas as pd


def generate_recommendations(
    building_id: str,
    readings: List[Dict[str, Any]],
    anomalies: List[Dict[str, Any]] | None = None,
) -> List[Dict[str, Any]]:
    """Analyze consumption patterns and anomalies to produce transparent rule-based recommendations."""
    if len(readings) < 6:
        return []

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

    overall_mean = float(df["consumption"].mean())
    overall_peak = float(df["consumption"].max())
    peak_row = df.loc[df["consumption"].idxmax()]
    hourly_mean = df.groupby("hour")["consumption"].mean()

    now = datetime.now(timezone.utc)
    recommendations: List[Dict[str, Any]] = []

    # Rule 1: Peak Demand Ratio & Flexible Load Shifting
    if overall_mean > 0 and (overall_peak / overall_mean) >= 1.35:
        peak_hours = hourly_mean[hourly_mean >= overall_mean * 1.15].index.tolist()
        peak_window = (
            f"{min(peak_hours):02d}:00–{max(peak_hours):02d}:59 UTC"
            if peak_hours
            else f"{int(peak_row['hour']):02d}:00 UTC"
        )
        # Analytical estimate: shifting 15% of peak-exceedance above mean
        excess_above_mean = max(0.0, overall_peak - overall_mean)
        est_peak_reduction = round(excess_above_mean * 0.15, 2)
        recommendations.append(
            {
                "recommendationId": f"{building_id}_rec_{uuid.uuid4().hex[:8]}",
                "buildingId": building_id,
                "title": "Peak Demand Load Shifting Opportunity",
                "recommendationType": "peak_shaving",
                "description": (
                    f"Peak consumption ({overall_peak:.2f} kWh) is "
                    f"{overall_peak / overall_mean:.2f}x the period average ({overall_mean:.2f} kWh), "
                    f"concentrated around {peak_window}. Shifting flexible loads (e.g., HVAC pre-cooling, "
                    "EV/equipment charging, or batch processes) out of this window can flatten peak demand."
                ),
                "supportingObservation": (
                    f"Maximum reading {overall_peak:.2f} kWh on {peak_row['timestamp'].strftime('%Y-%m-%d %H:%M UTC')} "
                    f"vs period mean {overall_mean:.2f} kWh."
                ),
                "suggestedAction": (
                    f"Reschedule non-critical flexible loads away from {peak_window} to off-peak hours."
                ),
                "estimatedImpact": (
                    f"Analytical estimate: up to {est_peak_reduction:.2f} kWh peak reduction if 15% of "
                    f"above-average peak demand ({excess_above_mean:.2f} kWh) is shifted (requires field validation)."
                ),
                "createdAt": now,
            }
        )

    # Rule 2: Repeated High-Consumption Hours
    repeated_high = hourly_mean[hourly_mean >= overall_mean * 1.20]
    if len(repeated_high) >= 2:
        top_hours_str = ", ".join(f"{int(h):02d}:00 ({v:.1f} kWh avg)" for h, v in repeated_high.items())
        daily_high_total = float(repeated_high.sum())
        est_daily_trim = round(daily_high_total * 0.08, 2)
        recommendations.append(
            {
                "recommendationId": f"{building_id}_rec_{uuid.uuid4().hex[:8]}",
                "buildingId": building_id,
                "title": "Repeated High-Consumption Operating Window",
                "recommendationType": "schedule_optimization",
                "description": (
                    "Multiple recurring hours exceed 120% of the building's overall mean load. "
                    "Staggering equipment startups and applying setpoint deadbands during these hours "
                    "can reduce sustained demand."
                ),
                "supportingObservation": f"Recurring high-load hours: {top_hours_str}.",
                "suggestedAction": (
                    "Stagger HVAC chiller/AHU startups by 15–30 minutes and audit simultaneous high-draw equipment."
                ),
                "estimatedImpact": (
                    f"Analytical estimate: ~{est_daily_trim:.2f} kWh/day if an 8% reduction is achieved across "
                    f"the {len(repeated_high)} recurring high-load hours ({daily_high_total:.2f} kWh/day combined; "
                    "requires operational verification)."
                ),
                "createdAt": now,
            }
        )

    # Rule 3: Overnight Baseload Audit (00:00 - 05:00)
    overnight = df[df["hour"].between(0, 5)]["consumption"]
    daytime = df[df["hour"].between(9, 17)]["consumption"]
    if not overnight.empty and not daytime.empty:
        overnight_avg = float(overnight.mean())
        daytime_avg = float(daytime.mean())
        if daytime_avg > 0 and (overnight_avg / daytime_avg) >= 0.45:
            ratio_pct = round((overnight_avg / daytime_avg) * 100.0, 1)
            # Analytical calculation: 10% overnight baseload trim across 6 overnight hours/day
            est_night_kwh = round(overnight_avg * 6.0 * 0.10, 2)
            recommendations.append(
                {
                    "recommendationId": f"{building_id}_rec_{uuid.uuid4().hex[:8]}",
                    "buildingId": building_id,
                    "title": "Elevated Overnight Baseload Review",
                    "recommendationType": "baseload_reduction",
                    "description": (
                        f"Overnight consumption (00:00–05:00) averages {overnight_avg:.2f} kWh, which is "
                        f"{ratio_pct}% of daytime load ({daytime_avg:.2f} kWh). Verify whether unoccupied "
                        "setback schedules are active for lighting, ventilation, and plug loads."
                    ),
                    "supportingObservation": (
                        f"00:00–05:00 mean = {overnight_avg:.2f} kWh vs 09:00–17:00 mean = {daytime_avg:.2f} kWh."
                    ),
                    "suggestedAction": (
                        "Audit Building Management System (BMS) night-setback schedules and non-essential standby loads."
                    ),
                    "estimatedImpact": (
                        f"Analytical estimate: ~{est_night_kwh:.2f} kWh/day if a 10% reduction in overnight "
                        f"baseload is realized over 6 night hours (0.10 × {overnight_avg:.2f} × 6; requires field validation)."
                    ),
                    "createdAt": now,
                }
            )

    # Rule 4: Anomaly Follow-Up Inspection
    anomalies = anomalies or []
    if anomalies:
        high_anoms = [a for a in anomalies if a.get("severity") == "high"]
        sample = high_anoms[0] if high_anoms else anomalies[0]
        ts_val = sample.get("timestamp")
        ts_str = ts_val.strftime("%Y-%m-%d %H:%M UTC") if isinstance(ts_val, datetime) else str(ts_val)
        recommendations.append(
            {
                "recommendationId": f"{building_id}_rec_{uuid.uuid4().hex[:8]}",
                "buildingId": building_id,
                "title": "Review Flagged Consumption Anomalies",
                "recommendationType": "anomaly_review",
                "description": (
                    f"{len(anomalies)} unusual consumption point(s) were detected ({len(high_anoms)} high severity). "
                    "Unusual readings may reflect special events, occupancy shifts, or control overrides rather than faults."
                ),
                "supportingObservation": (
                    f"Most prominent flag: {sample.get('observedConsumption')} kWh at {ts_str}."
                ),
                "suggestedAction": (
                    "Cross-check flagged timestamps with facility occupancy logs, event schedules, and HVAC overrides."
                ),
                "estimatedImpact": (
                    "Estimated impact not quantified automatically; depends on root-cause confirmation from facility logs."
                ),
                "createdAt": now,
            }
        )

    return recommendations
