from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    data_loaded: bool
    model_trained: bool


class SummaryResponse(BaseModel):
    total_rows: int
    start_date: str
    end_date: str
    latest_rate: float
    latest_change: float | None
    latest_direction: str
    model_status: str


class HistoryRow(BaseModel):
    date: str
    rate: float
    change: float | None
    direction: str
    factor_tags: str
    factor_summary: str


class HistoryResponse(BaseModel):
    rows: list[HistoryRow]


class FactorDistributionRow(BaseModel):
    category: str
    count: int
    percentage: float


class FactorsResponse(BaseModel):
    distribution: list[FactorDistributionRow]
    summary_table: dict[str, list[dict[str, Any]]]


class TrainResponse(BaseModel):
    status: str
    metrics: dict[str, Any]


class ForecastRequest(BaseModel):
    start_date: str = Field(..., description="Forecast start date in YYYY-MM-DD format")
    end_date: str = Field(..., description="Forecast end date in YYYY-MM-DD format")


class ForecastRow(BaseModel):
    date: str
    predicted_rate: float
    predicted_change: float
    predicted_direction: str
    confidence_band_low: float
    confidence_band_high: float


class ForecastResponse(BaseModel):
    rows: list[ForecastRow]


class MetricsResponse(BaseModel):
    model_status: str
    metrics: dict[str, Any] | None = None
