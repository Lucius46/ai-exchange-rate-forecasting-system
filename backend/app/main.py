from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .data_loader import LoadedDataset, load_datasets
from .factor_analysis import build_factor_summary_table, calculate_factor_distribution
from .feature_engineering import build_feature_frame
from .forecast import load_forecast_artifacts, forecast_range
from .schemas import (
    FactorsResponse,
    ForecastRequest,
    ForecastResponse,
    HealthResponse,
    HistoryResponse,
    MetricsResponse,
    SummaryResponse,
    TrainResponse,
)
from .train import load_metrics, train_model


@dataclass
class AppState:
    dataset: LoadedDataset | None = None
    feature_frame: pd.DataFrame | None = None
    metrics: dict[str, Any] | None = None
    model_trained: bool = False


state = AppState()

app = FastAPI(
    title="AI Exchange Rate forecasting system API",
    version="1.0.0",
    description="FastAPI service for USD/KRW analytics, factor monitoring, model training, and recursive forecasting.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _refresh_state() -> None:
    dataset = load_datasets()
    feature_frame = build_feature_frame(
        dataset.daily_df,
        date_column=dataset.date_column,
        rate_column=dataset.rate_column,
        event_calendar_df=dataset.event_calendar_df,
    )
    metrics = load_metrics()
    state.dataset = dataset
    state.feature_frame = feature_frame
    state.metrics = metrics
    state.model_trained = load_forecast_artifacts() is not None


@app.on_event("startup")
def on_startup() -> None:
    _refresh_state()


def _require_state() -> tuple[LoadedDataset, pd.DataFrame]:
    if state.dataset is None or state.feature_frame is None:
        _refresh_state()
    if state.dataset is None or state.feature_frame is None:
        raise HTTPException(status_code=500, detail="Dataset could not be loaded.")
    return state.dataset, state.feature_frame


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        data_loaded=state.dataset is not None,
        model_trained=state.model_trained,
    )


@app.get("/api/summary", response_model=SummaryResponse)
def summary() -> SummaryResponse:
    dataset, feature_frame = _require_state()
    latest_row = feature_frame.iloc[-1]
    latest_change = latest_row.get("change_1d_krw")
    model_status = "trained" if state.model_trained else "not_trained"
    return SummaryResponse(
        total_rows=len(feature_frame),
        start_date=feature_frame[dataset.date_column].min().strftime("%Y-%m-%d"),
        end_date=feature_frame[dataset.date_column].max().strftime("%Y-%m-%d"),
        latest_rate=round(float(latest_row[dataset.rate_column]), 4),
        latest_change=None if pd.isna(latest_change) else round(float(latest_change), 4),
        latest_direction=str(latest_row.get("direction_1d", "flat")),
        model_status=model_status,
    )


@app.get("/api/history", response_model=HistoryResponse)
def history(
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
) -> HistoryResponse:
    dataset, feature_frame = _require_state()
    scoped = feature_frame.copy()
    if start_date:
        scoped = scoped[scoped[dataset.date_column] >= pd.to_datetime(start_date)]
    if end_date:
        scoped = scoped[scoped[dataset.date_column] <= pd.to_datetime(end_date)]

    rows = [
        {
            "date": row[dataset.date_column].strftime("%Y-%m-%d"),
            "rate": round(float(row[dataset.rate_column]), 4),
            "change": None if pd.isna(row.get("change_1d_krw")) else round(float(row["change_1d_krw"]), 4),
            "direction": row.get("direction_1d", "flat"),
            "factor_tags": str(row.get("factor_tags", "") or ""),
            "factor_summary": str(row.get("daily_factor_summary", "") or ""),
        }
        for _, row in scoped.iterrows()
    ]
    return HistoryResponse(rows=rows)


@app.get("/api/factors", response_model=FactorsResponse)
def factors(
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
) -> FactorsResponse:
    dataset, feature_frame = _require_state()
    distribution = calculate_factor_distribution(
        feature_frame,
        start_date=start_date,
        end_date=end_date,
        date_column=dataset.date_column,
    )
    summary_table = build_factor_summary_table(
        factor_library_df=dataset.factor_library_df,
        factor_priority_df=dataset.factor_priority_df,
    )
    return FactorsResponse(distribution=distribution, summary_table=summary_table)


@app.post("/api/train", response_model=TrainResponse)
def train() -> TrainResponse:
    dataset, _ = _require_state()
    try:
        artifacts = train_model(dataset)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _refresh_state()
    return TrainResponse(status="trained", metrics=artifacts.metrics)


@app.post("/api/forecast", response_model=ForecastResponse)
def forecast(request: ForecastRequest) -> ForecastResponse:
    dataset, _ = _require_state()
    try:
        result = forecast_range(
            dataset=dataset,
            start_date=request.start_date,
            end_date=request.end_date,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return ForecastResponse(**result)


@app.get("/api/metrics", response_model=MetricsResponse)
def metrics() -> MetricsResponse:
    if not state.metrics:
        return MetricsResponse(model_status="not_trained", metrics=None)
    return MetricsResponse(model_status="trained", metrics=state.metrics)
