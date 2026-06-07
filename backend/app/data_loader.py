from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DAILY_DATA_FILE = DATA_DIR / "USD_KRW_daily_ml_data_with_factor_explanations.xlsx"
FACTOR_DATA_FILE = DATA_DIR / "USD_KRW_Influencing_Factors.xlsx"

FACTOR_TEXT_COLUMNS = [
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
]

OPTIONAL_EVENT_COLUMNS = [
    "is_fomc_day",
    "is_bok_mpb_day",
    "is_us_cpi_release_day",
    "event_count",
]

TEXTUAL_COLUMNS = {
    "usdkrw_spot_source",
    "source_url",
    "month_avg_source",
    "direction_1d",
    "krw_direction_1d",
    "move_level_1d",
    "target_next_1d_direction",
    "event_list",
    "factor_event_signal",
    "factor_market_move_signal",
    "macro_value_status",
    "data_quality",
    "note",
    "missing_macro_factor_list",
    "factor_data_status",
    "us_cpi_ref_month",
    *FACTOR_TEXT_COLUMNS,
}

MISSING_TOKENS = {
    "",
    "nan",
    "none",
    "null",
    "na",
    "n/a",
    "not_loaded",
    "missing",
}


@dataclass(slots=True)
class LoadedDataset:
    daily_df: pd.DataFrame
    factor_library_df: pd.DataFrame
    factor_priority_df: pd.DataFrame
    factor_summary_table: list[dict[str, Any]]
    event_calendar_df: pd.DataFrame
    date_column: str
    rate_column: str
    factor_text_columns: list[str]


def normalize_column_name(name: Any) -> str:
    normalized = str(name).strip().lower()
    normalized = normalized.replace("/", "_").replace("%", "pct")
    for token in [" ", "-", "(", ")", ".", "__"]:
        normalized = normalized.replace(token, "_")
    while "__" in normalized:
        normalized = normalized.replace("__", "_")
    return normalized.strip("_")


def _parse_maybe_excel_date(series: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(series, errors="coerce")

    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.notna().mean() > 0.85 and numeric.between(20000, 60000).mean() > 0.85:
        return pd.to_datetime("1899-12-30") + pd.to_timedelta(numeric, unit="D")

    return pd.to_datetime(series, errors="coerce")


def _detect_date_column(df: pd.DataFrame) -> str:
    candidates = [
        "date",
        "dates",
        "trading_date",
        "day_date",
        "observation_date",
    ]
    for candidate in candidates:
        if candidate in df.columns:
            return candidate

    best_column = None
    best_score = 0.0
    for column in df.columns:
        parsed = _parse_maybe_excel_date(df[column])
        score = float(parsed.notna().mean())
        if score > best_score:
            best_score = score
            best_column = column

    if best_column is None or best_score < 0.75:
        raise ValueError("Could not detect a valid date column in Daily_ML_Template.")
    return best_column


def _detect_rate_column(df: pd.DataFrame) -> str:
    candidates = [
        "usdkrw_spot",
        "spot",
        "rate",
        "close",
        "value",
        "usd_krw",
    ]
    for candidate in candidates:
        if candidate in df.columns:
            return candidate

    best_column = None
    best_score = 0.0
    for column in df.columns:
        if "source" in column or "url" in column:
            continue
        numeric = pd.to_numeric(df[column], errors="coerce")
        score = float(numeric.notna().mean())
        if score > best_score:
            best_score = score
            best_column = column

    if best_column is None or best_score < 0.6:
        raise ValueError(
            "Could not detect the USD/KRW spot column. Please check the Excel schema."
        )
    return best_column


def _normalize_missing_object_values(series: pd.Series) -> pd.Series:
    if not pd.api.types.is_object_dtype(series) and not pd.api.types.is_string_dtype(series):
        return series
    cleaned = series.astype("string").str.strip()
    cleaned = cleaned.mask(cleaned.str.lower().isin(MISSING_TOKENS))
    return cleaned


def _coerce_numeric_columns(df: pd.DataFrame, excluded_columns: set[str]) -> pd.DataFrame:
    result = df.copy()
    known_numeric = {
        "year",
        "quarter",
        "month",
        "day",
        "iso_week",
        "is_month_start",
        "is_month_end",
        "is_quarter_end",
        "usdkrw_spot",
        "usdkrw_month_avg",
        "prev_usdkrw_spot",
        "change_1d_krw",
        "change_1d_pct",
        "abs_change_1d_pct",
        "log_return_1d",
        "ma_5d",
        "ma_20d",
        "ma_60d",
        "ma_120d",
        "vol_5d_pct",
        "vol_20d_pct",
        "vol_60d_pct",
        "mom_5d_pct",
        "mom_20d_pct",
        "mom_60d_pct",
        "zscore_20d",
        "target_next_1d_change_pct",
        "target_next_5d_change_pct",
        "is_fomc_day",
        "fomc_sep",
        "is_bok_mpb_day",
        "is_us_cpi_release_day",
        "event_count",
        "observed_pressure_score",
        "us_10y_yield",
        "us_2y_yield",
        "fed_funds",
        "sofr",
        "dollar_index",
        "vix",
        "wti_oil",
        "usdcny",
        "usdjpy",
        "loaded_macro_factor_count",
    }

    for column in result.columns:
        if column in excluded_columns:
            result[column] = _normalize_missing_object_values(result[column])
            continue
        if pd.api.types.is_numeric_dtype(result[column]):
            continue
        cleaned = _normalize_missing_object_values(result[column])
        numeric = pd.to_numeric(cleaned, errors="coerce")
        non_null_count = int(numeric.notna().sum())
        if column in known_numeric or non_null_count >= max(30, int(len(result) * 0.02)):
            result[column] = numeric
        else:
            result[column] = cleaned
    return result


def _load_event_calendar(path: Path) -> pd.DataFrame:
    event_calendar = pd.read_excel(path, sheet_name="Official_Event_Calendar", engine="openpyxl")
    event_calendar.columns = [normalize_column_name(column) for column in event_calendar.columns]
    if "date" in event_calendar.columns:
        event_calendar["date"] = _parse_maybe_excel_date(event_calendar["date"])
        event_calendar = event_calendar.dropna(subset=["date"]).copy()
        event_calendar["date"] = event_calendar["date"].dt.normalize()
    return event_calendar


def _build_factor_summary_table(
    factor_library_df: pd.DataFrame,
    factor_priority_df: pd.DataFrame,
) -> list[dict[str, Any]]:
    if factor_library_df.empty:
        return []

    summary = (
        factor_library_df.groupby(["category", "importance"], dropna=False)
        .size()
        .reset_index(name="factor_count")
        .sort_values(["category", "factor_count"], ascending=[True, False])
    )

    priority_records = []
    if not factor_priority_df.empty and "level" in factor_priority_df.columns:
        priority_counts = (
            factor_priority_df.groupby("level", dropna=False)
            .size()
            .reset_index(name="priority_count")
        )
        priority_records = priority_counts.to_dict(orient="records")

    return [
        {
            "category_priority_breakdown": summary.to_dict(orient="records"),
            "priority_overview": priority_records,
        }
    ]


def load_datasets() -> LoadedDataset:
    if not DAILY_DATA_FILE.exists():
        raise FileNotFoundError(
            f"Missing daily Excel file at {DAILY_DATA_FILE}. Place the provided file in data/."
        )
    if not FACTOR_DATA_FILE.exists():
        raise FileNotFoundError(
            f"Missing factor dictionary Excel file at {FACTOR_DATA_FILE}. Place the provided file in data/."
        )

    daily_df = pd.read_excel(
        DAILY_DATA_FILE,
        sheet_name="Daily_ML_Template",
        engine="openpyxl",
    )
    daily_df.columns = [normalize_column_name(column) for column in daily_df.columns]

    date_column = _detect_date_column(daily_df)
    rate_column = _detect_rate_column(daily_df)

    daily_df[date_column] = _parse_maybe_excel_date(daily_df[date_column])
    daily_df = daily_df.dropna(subset=[date_column]).copy()
    daily_df[date_column] = daily_df[date_column].dt.normalize()

    excluded_from_numeric = set(TEXTUAL_COLUMNS) | {date_column}
    daily_df = _coerce_numeric_columns(daily_df, excluded_columns=excluded_from_numeric)

    daily_df[rate_column] = pd.to_numeric(daily_df[rate_column], errors="coerce")
    daily_df = daily_df.dropna(subset=[rate_column]).copy()
    daily_df = (
        daily_df.sort_values(date_column)
        .drop_duplicates(subset=[date_column], keep="last")
        .reset_index(drop=True)
    )

    for column in FACTOR_TEXT_COLUMNS:
        if column not in daily_df.columns:
            daily_df[column] = ""
        daily_df[column] = daily_df[column].fillna("").astype(str)

    for column in OPTIONAL_EVENT_COLUMNS:
        if column not in daily_df.columns:
            daily_df[column] = 0
        daily_df[column] = pd.to_numeric(daily_df[column], errors="coerce").fillna(0.0)

    factor_library_df = pd.read_excel(
        FACTOR_DATA_FILE,
        sheet_name="Factor_Library",
        engine="openpyxl",
    )
    factor_library_df.columns = [
        normalize_column_name(column) for column in factor_library_df.columns
    ]

    factor_priority_df = pd.read_excel(
        FACTOR_DATA_FILE,
        sheet_name="Feature_Priority",
        engine="openpyxl",
    )
    factor_priority_df.columns = [
        normalize_column_name(column) for column in factor_priority_df.columns
    ]

    factor_summary_table = _build_factor_summary_table(
        factor_library_df=factor_library_df,
        factor_priority_df=factor_priority_df,
    )

    event_calendar_df = _load_event_calendar(DAILY_DATA_FILE)

    return LoadedDataset(
        daily_df=daily_df,
        factor_library_df=factor_library_df,
        factor_priority_df=factor_priority_df,
        factor_summary_table=factor_summary_table,
        event_calendar_df=event_calendar_df,
        date_column=date_column,
        rate_column=rate_column,
        factor_text_columns=FACTOR_TEXT_COLUMNS.copy(),
    )
