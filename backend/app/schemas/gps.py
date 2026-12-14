from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


GpsSource = Literal["SIMULATOR", "DEVICE", "OFFLINE_SYNC"]
ConnectivityStatus = Literal["ONLINE", "OFFLINE_QUEUED"]


class GpsEventCreate(BaseModel):
    client_event_id: str = Field(min_length=4, max_length=64)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    accuracy_m: Optional[float] = Field(default=12.0, ge=0.0, le=10000.0)
    speed_mps: float = Field(default=0.0, ge=0.0, le=100.0)
    heading_deg: float = Field(default=0.0, ge=0.0, le=360.0)
    gps_available: bool = True
    connectivity_status: ConnectivityStatus = "ONLINE"
    is_simulated: bool = True
    source: GpsSource = "SIMULATOR"
    recorded_at: datetime

    @model_validator(mode="after")
    def check_coords_when_available(self) -> "GpsEventCreate":
        if self.gps_available and (self.latitude is None or self.longitude is None):
            raise ValueError("latitude and longitude are required when gps_available is True")
        return self


class GpsBatchRequest(BaseModel):
    events: List[GpsEventCreate] = Field(min_length=1, max_length=100)


class GpsEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    client_event_id: str
    latitude: Optional[float]
    longitude: Optional[float]
    accuracy_m: Optional[float]
    speed_mps: float
    heading_deg: float
    gps_available: bool
    connectivity_status: str
    is_simulated: bool
    source: str
    route_deviation_m: float
    stop_duration_s: float
    signal_loss_duration_s: float
    recorded_at: datetime
    ingested_at: datetime
    disclosure_applied: Optional[str] = None


class RiskAssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    gps_event_id: Optional[uuid.UUID]
    risk_score: float
    risk_category: str
    rule_score: float
    ml_risk_score: Optional[float]
    ml_prediction: str
    model_confidence: float
    gps_reliability: float
    model_version: str
    triggered_rules: List[Dict[str, Any]]
    feature_vector: Dict[str, Any]
    feature_contributions: List[Dict[str, Any]]
    explainable_assessment: str
    recommended_action: str
    created_at: datetime


class GpsIngestResult(BaseModel):
    gps_event: GpsEventResponse
    risk_assessment: Optional[RiskAssessmentResponse]
    idempotent_duplicate: bool = False
    session_lifecycle_status: str
    session_journey_stage: str


class GpsBatchResult(BaseModel):
    processed_count: int
    duplicate_count: int
    results: List[GpsIngestResult]
