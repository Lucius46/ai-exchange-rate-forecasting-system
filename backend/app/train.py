from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from .data_loader import LoadedDataset
from .feature_engineering import assemble_model_features, build_feature_frame
from .model import GRUForecastModel

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = PROJECT_ROOT / "backend" / "models"
OUTPUTS_DIR = PROJECT_ROOT / "backend" / "outputs"
MODEL_PATH = MODELS_DIR / "usdkrw_model.pt"
PREPROCESSOR_PATH = MODELS_DIR / "usdkrw_preprocessing.joblib"
METRICS_PATH = MODELS_DIR / "usdkrw_metrics.json"
PREDICTIONS_PATH = OUTPUTS_DIR / "usdkrw_test_predictions.csv"

WINDOW_SIZE = 60
DEFAULT_MODEL_CONFIG = {
    "hidden_size": 64,
    "num_layers": 2,
    "dropout": 0.2,
}

EXCLUDED_FEATURE_COLUMNS = {
    "source_url",
    "usdkrw_spot_source",
    "month_avg_source",
    "direction_1d",
    "krw_direction_1d",
    "move_level_1d",
    "target_next_1d_change_pct",
    "target_next_1d_direction",
    "target_next_5d_change_pct",
    "target_next_rate",
    "target_date",
    "event_list",
    "factor_event_signal",
    "factor_market_move_signal",
    "macro_value_status",
    "data_quality",
    "note",
    "daily_factor_summary",
    "main_factor_group",
    "event_factor",
    "technical_trend_factor",
    "momentum_5d_factor",
    "momentum_20d_factor",
    "volatility_20d_factor",
    "move_size_factor",
    "rate_direction_factor",
    "factor_tags",
    "factor_interpretation_note",
    "missing_macro_factor_list",
    "factor_data_status",
    "us_cpi_ref_month",
    "weekday",
}


@dataclass(slots=True)
class TrainingArtifacts:
    feature_frame: pd.DataFrame
    base_feature_columns: list[str]
    model_feature_columns: list[str]
    metrics: dict[str, Any]


def _select_base_feature_columns(
    feature_frame: pd.DataFrame,
    date_column: str,
    rate_column: str,
) -> list[str]:
    feature_columns: list[str] = []
    for column in feature_frame.columns:
        if column == date_column or column in EXCLUDED_FEATURE_COLUMNS:
            continue
        if not pd.api.types.is_numeric_dtype(feature_frame[column]):
            continue
        if feature_frame[column].notna().sum() < 30:
            continue
        if feature_frame[column].nunique(dropna=True) <= 1:
            continue
        feature_columns.append(column)

    if rate_column in feature_frame.columns and rate_column not in feature_columns:
        feature_columns.insert(0, rate_column)
    return feature_columns


def _build_sequence_arrays(
    x_all: np.ndarray,
    y_all: np.ndarray,
    current_rates: np.ndarray,
    target_dates: np.ndarray,
    date_index_start: int,
    date_index_end: int,
    window_size: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    sequences = []
    targets = []
    rates = []
    dates = []

    for target_index in range(max(window_size - 1, date_index_start), date_index_end):
        start_idx = target_index - window_size + 1
        end_idx = target_index + 1
        sequences.append(x_all[start_idx:end_idx])
        targets.append(y_all[target_index])
        rates.append(current_rates[target_index])
        dates.append(target_dates[target_index])

    return (
        np.asarray(sequences, dtype=np.float32),
        np.asarray(targets, dtype=np.float32),
        np.asarray(rates, dtype=np.float32),
        np.asarray(dates),
    )


def _inverse_transform_target(
    values: np.ndarray,
    target_scaler: StandardScaler,
) -> np.ndarray:
    return target_scaler.inverse_transform(values.reshape(-1, 1)).reshape(-1)


def _calculate_metrics(
    actual: np.ndarray,
    predicted: np.ndarray,
    previous_rate: np.ndarray,
) -> dict[str, float]:
    mae = mean_absolute_error(actual, predicted)
    rmse = float(np.sqrt(mean_squared_error(actual, predicted)))
    safe_actual = np.where(np.abs(actual) < 1e-8, np.nan, actual)
    mape = np.nanmean(np.abs((actual - predicted) / safe_actual)) * 100.0

    actual_direction = np.sign(actual - previous_rate)
    predicted_direction = np.sign(predicted - previous_rate)
    direction_accuracy = float((actual_direction == predicted_direction).mean() * 100.0)

    return {
        "mae": round(float(mae), 4),
        "rmse": round(rmse, 4),
        "mape": round(float(mape), 4),
        "direction_accuracy": round(direction_accuracy, 2),
    }


def _evaluate_model(
    model: GRUForecastModel,
    x_values: np.ndarray,
    y_values: np.ndarray,
    current_rates: np.ndarray,
    target_scaler: StandardScaler,
) -> tuple[dict[str, float], np.ndarray, np.ndarray]:
    model.eval()
    with torch.no_grad():
        predictions_scaled = model(torch.tensor(x_values, dtype=torch.float32)).cpu().numpy()
    predicted = _inverse_transform_target(predictions_scaled, target_scaler)
    actual = _inverse_transform_target(y_values, target_scaler)
    metrics = _calculate_metrics(actual=actual, predicted=predicted, previous_rate=current_rates)
    return metrics, actual, predicted


def train_model(
    dataset: LoadedDataset,
    window_size: int = WINDOW_SIZE,
    epochs: int = 80,
    learning_rate: float = 1e-3,
    batch_size: int = 64,
) -> TrainingArtifacts:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    feature_frame = build_feature_frame(
        dataset.daily_df,
        date_column=dataset.date_column,
        rate_column=dataset.rate_column,
        event_calendar_df=dataset.event_calendar_df,
    )

    base_feature_columns = _select_base_feature_columns(
        feature_frame=feature_frame,
        date_column=dataset.date_column,
        rate_column=dataset.rate_column,
    )
    if not base_feature_columns:
        raise ValueError("No usable numeric feature columns were found for model training.")

    model_features = assemble_model_features(feature_frame, base_feature_columns=base_feature_columns)
    model_feature_columns = model_features.columns.tolist()

    x_base = model_features.iloc[:-1].copy()
    y_base = feature_frame["target_next_rate"].iloc[:-1].copy()
    current_rates = feature_frame[dataset.rate_column].iloc[:-1].to_numpy(dtype=np.float32)
    target_dates = feature_frame["target_date"].iloc[:-1].to_numpy()

    total_observations = len(x_base)
    train_end = int(total_observations * 0.70)
    val_end = int(total_observations * 0.85)
    if train_end <= window_size:
        raise ValueError("Not enough training observations to build the requested 60-day windows.")

    imputer = SimpleImputer(strategy="median")
    feature_scaler = StandardScaler()
    target_scaler = StandardScaler()

    x_train_fit = imputer.fit_transform(x_base.iloc[:train_end])
    feature_scaler.fit(x_train_fit)
    target_scaler.fit(y_base.iloc[:train_end].to_numpy().reshape(-1, 1))

    x_all = feature_scaler.transform(imputer.transform(x_base))
    y_all = target_scaler.transform(y_base.to_numpy().reshape(-1, 1)).reshape(-1)

    x_train, y_train, _, _ = _build_sequence_arrays(
        x_all=x_all,
        y_all=y_all,
        current_rates=current_rates,
        target_dates=target_dates,
        date_index_start=0,
        date_index_end=train_end,
        window_size=window_size,
    )
    x_val, y_val, val_prev_rates, val_dates = _build_sequence_arrays(
        x_all=x_all,
        y_all=y_all,
        current_rates=current_rates,
        target_dates=target_dates,
        date_index_start=train_end,
        date_index_end=val_end,
        window_size=window_size,
    )
    x_test, y_test, test_prev_rates, test_dates = _build_sequence_arrays(
        x_all=x_all,
        y_all=y_all,
        current_rates=current_rates,
        target_dates=target_dates,
        date_index_start=val_end,
        date_index_end=total_observations,
        window_size=window_size,
    )

    train_loader = DataLoader(
        TensorDataset(
            torch.tensor(x_train, dtype=torch.float32),
            torch.tensor(y_train, dtype=torch.float32),
        ),
        batch_size=batch_size,
        shuffle=False,
    )
    val_tensor = torch.tensor(x_val, dtype=torch.float32)
    val_target_tensor = torch.tensor(y_val, dtype=torch.float32)

    model = GRUForecastModel(
        input_size=x_train.shape[-1],
        hidden_size=DEFAULT_MODEL_CONFIG["hidden_size"],
        num_layers=DEFAULT_MODEL_CONFIG["num_layers"],
        dropout=DEFAULT_MODEL_CONFIG["dropout"],
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    criterion = nn.MSELoss()

    best_state: dict[str, torch.Tensor] | None = None
    best_val_loss = float("inf")
    patience = 12
    patience_counter = 0

    for _ in range(epochs):
        model.train()
        for batch_x, batch_y in train_loader:
            optimizer.zero_grad()
            predictions = model(batch_x)
            loss = criterion(predictions, batch_y)
            loss.backward()
            optimizer.step()

        model.eval()
        with torch.no_grad():
            val_predictions = model(val_tensor)
            val_loss = criterion(val_predictions, val_target_tensor).item()

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            best_state = {key: value.detach().clone() for key, value in model.state_dict().items()}
            patience_counter = 0
        else:
            patience_counter += 1

        if patience_counter >= patience:
            break

    if best_state is None:
        raise RuntimeError("Training did not produce a valid model state.")

    model.load_state_dict(best_state)

    validation_metrics, val_actual, val_predicted = _evaluate_model(
        model=model,
        x_values=x_val,
        y_values=y_val,
        current_rates=val_prev_rates,
        target_scaler=target_scaler,
    )
    test_metrics, test_actual, test_predicted = _evaluate_model(
        model=model,
        x_values=x_test,
        y_values=y_test,
        current_rates=test_prev_rates,
        target_scaler=target_scaler,
    )

    residual_std = float(np.std(val_actual - val_predicted, ddof=1)) if len(val_actual) > 1 else 0.0

    prediction_output = pd.DataFrame(
        {
            "date": pd.to_datetime(test_dates),
            "actual_rate": test_actual,
            "predicted_rate": test_predicted,
            "previous_rate": test_prev_rates,
            "predicted_change": test_predicted - test_prev_rates,
            "actual_change": test_actual - test_prev_rates,
        }
    )
    prediction_output["predicted_direction"] = np.where(
        prediction_output["predicted_change"] > 0,
        "up_usd_stronger_krw_weaker",
        np.where(
            prediction_output["predicted_change"] < 0,
            "down_usd_weaker_krw_stronger",
            "flat",
        ),
    )
    prediction_output.to_csv(PREDICTIONS_PATH, index=False)

    metadata = {
        "window_size": window_size,
        "base_feature_columns": base_feature_columns,
        "model_feature_columns": model_feature_columns,
        "date_column": dataset.date_column,
        "rate_column": dataset.rate_column,
        "residual_std": residual_std,
        "train_end": train_end,
        "val_end": val_end,
        "total_observations": total_observations,
        "model_config": DEFAULT_MODEL_CONFIG,
    }

    joblib.dump(
        {
            "imputer": imputer,
            "feature_scaler": feature_scaler,
            "target_scaler": target_scaler,
            "metadata": metadata,
        },
        PREPROCESSOR_PATH,
    )

    torch.save(
        {
            "state_dict": model.state_dict(),
            "input_size": len(model_feature_columns),
            **DEFAULT_MODEL_CONFIG,
        },
        MODEL_PATH,
    )

    metrics = {
        "model_status": "trained",
        "trained_at": pd.Timestamp.utcnow().isoformat(),
        "train_split_ratio": 0.70,
        "validation_split_ratio": 0.15,
        "test_split_ratio": 0.15,
        "window_size": window_size,
        "feature_count": len(model_feature_columns),
        "validation_metrics": validation_metrics,
        "test_metrics": test_metrics,
        "residual_std": round(residual_std, 4),
        "predictions_csv": str(PREDICTIONS_PATH.relative_to(PROJECT_ROOT)),
    }

    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    return TrainingArtifacts(
        feature_frame=feature_frame,
        base_feature_columns=base_feature_columns,
        model_feature_columns=model_feature_columns,
        metrics=metrics,
    )


def load_metrics() -> dict[str, Any] | None:
    if not METRICS_PATH.exists():
        return None
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
