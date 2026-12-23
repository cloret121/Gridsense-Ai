"""Unit tests for CSV validation, cleaning, and preprocessing."""

from backend.services.csv_processor import parse_and_clean_csv


def test_valid_csv_with_dirty_rows_cleaned():
    csv_text = (
        "timestamp,electricity_consumption\n"
        "2026-01-01T02:00:00Z,150.5\n"
        "2026-01-01T00:00:00Z,120.0\n"
        "2026-01-01T00:00:00Z,125.0\n"  # duplicate timestamp
        "2026-01-01T01:00:00Z,-45.0\n"  # negative value
        "2026-01-01T03:00:00Z,\n"       # missing value
        "bad-date,110.0\n"              # invalid timestamp
    ).encode("utf-8")

    result = parse_and_clean_csv(csv_text, building_id="bld-test")
    assert result.valid is True
    assert result.total_rows == 6
    assert result.valid_rows == 2
    assert result.missing_values_removed == 1
    assert result.negative_or_invalid_removed == 2
    assert result.duplicates_removed == 1
    assert result.cleaned_records[0]["electricityConsumption"] == 120.0
    assert result.cleaned_records[1]["electricityConsumption"] == 150.5


def test_missing_required_columns_rejected():
    csv_text = b"time,kwh\n2026-01-01T00:00:00Z,100\n"
    result = parse_and_clean_csv(csv_text, building_id="bld-test")
    assert result.valid is False
    assert any("Missing required column" in e for e in result.errors)


def test_empty_csv_rejected():
    result = parse_and_clean_csv(b"", building_id="bld-test")
    assert result.valid is False
    assert len(result.errors) >= 1


def test_all_invalid_rows_rejected():
    csv_text = b"timestamp,electricity_consumption\n2026-01-01T00:00:00Z,-10\nbad,abc\n"
    result = parse_and_clean_csv(csv_text, building_id="bld-test")
    assert result.valid is False
    assert result.valid_rows == 0
