from __future__ import annotations

import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import torch

from .data_loader import LoadedDataset
from .feature_engineering import (
    assemble_model_features,
    build_feature_frame,
    build_future_observation,
)
from .model import GRUForecastModel
from .train import MODEL_PATH, PREPROCESSOR_PATH


@dataclass(slots=True)
class ForecastArtifacts:
    model: GRUForecastModel
    imputer: Any
    feature_scaler: Any
    target_scaler: Any
    metadata: dict[str, Any]


def load_forecast_artifacts() -> ForecastArtifacts | None:
    if not MODEL_PATH.exists() or not PREPROCESSOR_PATH.exists():
        return None

    state = torch.load(MODEL_PATH, map_location="cpu")
    preprocessors = joblib.load(PREPROCESSOR_PATH)
    metadata = preprocessors["metadata"]

    model = GRUForecastModel(
        input_size=state["input_size"],
        hidden_size=state["hidden_size"],
        num_layers=state["num_layers"],
        dropout=state["dropout"],
    )
    model.load_state_dict(state["state_dict"])
    model.eval()

    return ForecastArtifacts(
        model=model,
        imputer=preprocessors["imputer"],
        feature_scaler=preprocessors["feature_scaler"],
        target_scaler=preprocessors["target_scaler"],
        metadata=metadata,
    )


def _direction_label(change_value: float) -> str:
    if change_value > 0:
        return "up_usd_stronger_krw_weaker"
    if change_value < 0:
        return "down_usd_weaker_krw_stronger"
    return "flat"


def _predict_next_rate(
    feature_frame: pd.DataFrame,
    artifacts: ForecastArtifacts,
) -> float:
    base_feature_columns = artifacts.metadata["base_feature_columns"]
    model_frame = assemble_model_features(feature_frame, base_feature_columns=base_feature_columns)
    last_window = model_frame.iloc[-artifacts.metadata["window_size"] :].copy()
    transformed = artifacts.feature_scaler.transform(
        artifacts.imputer.transform(last_window[artifacts.metadata["model_feature_columns"]])
    )
    input_tensor = torch.tensor(transformed[np.newaxis, :, :], dtype=torch.float32)
    with torch.no_grad():
        prediction_scaled = artifacts.model(input_tensor).cpu().numpy().reshape(-1)
    prediction = artifacts.target_scaler.inverse_transform(prediction_scaled.reshape(-1, 1)).reshape(-1)
    return float(prediction[0])


def forecast_range(
    dataset: LoadedDataset,
    start_date: str,
    end_date: str,
) -> dict[str, Any]:
    artifacts = load_forecast_artifacts()
    if artifacts is None:
        raise FileNotFoundError("Model artifacts were not found. Train the model first.")

    requested_start = pd.to_datetime(start_date).normalize()
    requested_end = pd.to_datetime(end_date).normalize()
    if requested_end < requested_start:
        raise ValueError("end_date must be the same as or later than start_date.")

    raw_history = dataset.daily_df.copy()
    raw_history[dataset.date_column] = pd.to_datetime(raw_history[dataset.date_column]).dt.normalize()
    raw_history = raw_history.sort_values(dataset.date_column).reset_index(drop=True)

    latest_date = pd.Timestamp(raw_history[dataset.date_column].max()).normalize()
    first_forecastable_date = latest_date + pd.offsets.BDay(1)
    if requested_end < first_forecastable_date:
        raise ValueError(
            f"Forecast range must be in the future. Latest historical date is {latest_date.date()}."
        )

    all_future_dates = pd.bdate_range(first_forecastable_date, requested_end, freq="B")
    if len(all_future_dates) == 0:
        raise ValueError("No business days were found in the requested forecast range.")

    forecast_rows: list[dict[str, Any]] = []
    simulation_raw = raw_history.copy()

    for step_index, forecast_date in enumerate(all_future_dates, start=1):
        simulation_features = build_feature_frame(
            simulation_raw,
            date_column=dataset.date_column,
            rate_column=dataset.rate_column,
            event_calendar_df=dataset.event_calendar_df,
        )
        if len(simulation_features) < artifacts.metadata["window_size"]:
            raise ValueError("Not enough history is available to create the forecast window.")

        predicted_rate = _predict_next_rate(simulation_features, artifacts)
        previous_rate = float(simulation_raw[dataset.rate_column].iloc[-1])
        predicted_change = predicted_rate - previous_rate
        band_width = artifacts.metadata["residual_std"] * (step_index ** 0.5) * 1.96

        forecast_rows.append(
            {
                "date": forecast_date,
                "predicted_rate": round(predicted_rate, 4),
                "predicted_change": round(predicted_change, 4),
                "predicted_direction": _direction_label(predicted_change),
                "confidence_band_low": round(predicted_rate - band_width, 4),
                "confidence_band_high": round(predicted_rate + band_width, 4),
            }
        )

        future_row = build_future_observation(
            columns=simulation_raw.columns.tolist(),
            date_column=dataset.date_column,
            rate_column=dataset.rate_column,
            future_date=forecast_date,
            predicted_rate=predicted_rate,
            event_calendar_df=dataset.event_calendar_df,
        )
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore",
                message="The behavior of DataFrame concatenation with empty or all-NA entries is deprecated.*",
                category=FutureWarning,
            )
            simulation_raw.loc[len(simulation_raw)] = [
                future_row.get(column, np.nan) for column in simulation_raw.columns
            ]

    forecast_df = pd.DataFrame(forecast_rows)
    forecast_df = forecast_df[
        (forecast_df["date"] >= requested_start) & (forecast_df["date"] <= requested_end)
    ].copy()
    if forecast_df.empty:
        raise ValueError(
            f"No forecast rows fall inside the requested range. First available date is {first_forecastable_date.date()}."
        )

    return {
        "rows": [
            {
                **row,
                "date": pd.Timestamp(row["date"]).strftime("%Y-%m-%d"),
            }
            for row in forecast_df.to_dict(orient="records")
        ]
    }
