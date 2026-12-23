"""Pydantic schemas aligned with Firestore collections and API payloads."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class UserRecord(BaseModel):
    userId: str
    name: str
    email: str
    createdAt: datetime


class BuildingRecord(BaseModel):
    buildingId: str
    ownerId: str
    buildingName: str
    buildingType: str = "Commercial / Academic"
    location: str = "Unspecified"
    description: str = ""
    createdAt: datetime
    isDemo: bool = False


class EnergyReadingRecord(BaseModel):
    readingId: str
    buildingId: str
    timestamp: datetime
    electricityConsumption: float
    unit: str = "kWh"
    source: str = "csv_upload"
    createdAt: datetime


class ForecastRecord(BaseModel):
    forecastId: str
    buildingId: str
    timestamp: datetime
    predictedConsumption: float
    modelName: str
    createdAt: datetime


class AnomalyRecord(BaseModel):
    anomalyId: str
    buildingId: str
    timestamp: datetime
    observedConsumption: float
    anomalyScore: float
    severity: str
    explanation: str
    createdAt: datetime


class RecommendationRecord(BaseModel):
    recommendationId: str
    buildingId: str
    title: str
    description: str
    recommendationType: str
    estimatedImpact: str
    supportingObservation: Optional[str] = None
    suggestedAction: Optional[str] = None
    createdAt: datetime


class ModelMetricRecord(BaseModel):
    metricId: str
    buildingId: str
    modelName: str
    mae: float
    rmse: float
    baselineModel: Optional[str] = None
    baselineMae: Optional[float] = None
    baselineRmse: Optional[float] = None
    trainCount: Optional[int] = None
    testCount: Optional[int] = None
    evaluationDate: datetime


class CsvValidationIssue(BaseModel):
    issueType: str
    count: int
    details: str


class CsvPreviewResponse(BaseModel):
    valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    totalRows: int = 0
    validRows: int = 0
    missingValuesRemoved: int = 0
    duplicatesRemoved: int = 0
    negativeOrInvalidRemoved: int = 0
    previewRows: List[Dict[str, Any]] = Field(default_factory=list)
    minTimestamp: Optional[str] = None
    maxTimestamp: Optional[str] = None


class CsvUploadResponse(CsvPreviewResponse):
    building: Optional[BuildingRecord] = None
    savedCount: int = 0
    storagePath: Optional[str] = None
