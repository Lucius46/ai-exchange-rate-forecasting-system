from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

FACTOR_FALLBACK_COLUMNS = [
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

EVENT_FLAG_COLUMNS = [
    "is_fomc_day",
    "is_bok_mpb_day",
    "is_us_cpi_release_day",
]


def _event_flags_for_date(
    date_value: pd.Timestamp,
    event_calendar_df: pd.DataFrame | None,
) -> dict[str, int]:
    flags = {column: 0 for column in EVENT_FLAG_COLUMNS}
    if event_calendar_df is None or event_calendar_df.empty:
        return flags

    date_matches = event_calendar_df[event_calendar_df["date"] == pd.Timestamp(date_value).normalize()]
    if date_matches.empty:
        return flags

    event_types = set(date_matches.get("event_type", pd.Series(dtype="string")).astype(str).str.lower())
    event_names = set(date_matches.get("event_name", pd.Series(dtype="string")).astype(str).str.lower())

    if "fed" in event_types or any("fomc" in name for name in event_names):
        flags["is_fomc_day"] = 1
    if "bok" in event_types or any("bok" in name or "monetary policy board" in name for name in event_names):
        flags["is_bok_mpb_day"] = 1
    if any("cpi" in name for name in event_names):
        flags["is_us_cpi_release_day"] = 1

    return flags


def _apply_event_calendar_flags(
    df: pd.DataFrame,
    date_column: str,
    event_calendar_df: pd.DataFrame | None,
) -> pd.DataFrame:
    result = df.copy()
    for column in EVENT_FLAG_COLUMNS:
        if column not in result.columns:
            result[column] = 0

    for idx, row in result.iterrows():
        auto_flags = _event_flags_for_date(row[date_column], event_calendar_df)
        for column, value in auto_flags.items():
            current = result.at[idx, column]
            if pd.isna(current) or float(current) == 0.0:
                result.at[idx, column] = value

    for column in EVENT_FLAG_COLUMNS:
        result[column] = pd.to_numeric(result[column], errors="coerce").fillna(0).astype(int)

    if "event_count" not in result.columns:
        result["event_count"] = 0
    result["event_count"] = pd.to_numeric(result["event_count"], errors="coerce")
    derived_event_count = result[EVENT_FLAG_COLUMNS].sum(axis=1)
    result["event_count"] = result["event_count"].fillna(derived_event_count)
    result["event_count"] = np.maximum(result["event_count"], derived_event_count).astype(int)

    if "event_list" not in result.columns:
        result["event_list"] = ""
    result["event_list"] = result["event_list"].fillna("").astype(str)
    return result


def build_feature_frame(
    daily_df: pd.DataFrame,
    date_column: str,
    rate_column: str,
    event_calendar_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    df = daily_df.copy()
    df[date_column] = pd.to_datetime(df[date_column]).dt.normalize()
    df = df.sort_values(date_column).reset_index(drop=True)

    df = _apply_event_calendar_flags(df, date_column=date_column, event_calendar_df=event_calendar_df)

    rate = pd.to_numeric(df[rate_column], errors="coerce")
    df["return_1d"] = rate.diff()
    df["pct_change_1d"] = rate.pct_change() * 100.0
    df["abs_pct_change_1d"] = df["pct_change_1d"].abs()
    df["ma_5"] = rate.rolling(window=5, min_periods=1).mean()
    df["ma_20"] = rate.rolling(window=20, min_periods=1).mean()
    df["ma_60"] = rate.rolling(window=60, min_periods=1).mean()
    df["ma_120"] = rate.rolling(window=120, min_periods=1).mean()
    df["vol_5"] = df["pct_change_1d"].rolling(window=5, min_periods=2).std()
    df["vol_20"] = df["pct_change_1d"].rolling(window=20, min_periods=2).std()
    df["vol_60"] = df["pct_change_1d"].rolling(window=60, min_periods=2).std()
    df["momentum_5"] = rate.diff(periods=5)
    df["momentum_20"] = rate.diff(periods=20)
    df["momentum_60"] = rate.diff(periods=60)
    df["rate_vs_ma20"] = (rate / df["ma_20"]) - 1.0
    df["rate_vs_ma60"] = (rate / df["ma_60"]) - 1.0
    df["day_of_week"] = df[date_column].dt.dayofweek
    df["month"] = df[date_column].dt.month
    df["quarter"] = df[date_column].dt.quarter
    df["is_month_end"] = df[date_column].dt.is_month_end.astype(int)
    df["is_quarter_end"] = df[date_column].dt.is_quarter_end.astype(int)

    if "change_1d_krw" not in df.columns:
        df["change_1d_krw"] = df["return_1d"]
    else:
        df["change_1d_krw"] = pd.to_numeric(df["change_1d_krw"], errors="coerce").fillna(df["return_1d"])

    if "change_1d_pct" not in df.columns:
        df["change_1d_pct"] = df["pct_change_1d"]
    else:
        df["change_1d_pct"] = pd.to_numeric(df["change_1d_pct"], errors="coerce").fillna(df["pct_change_1d"])

    if "abs_change_1d_pct" not in df.columns:
        df["abs_change_1d_pct"] = df["abs_pct_change_1d"]
    else:
        df["abs_change_1d_pct"] = pd.to_numeric(df["abs_change_1d_pct"], errors="coerce").fillna(df["abs_pct_change_1d"])

    if "direction_1d" not in df.columns:
        df["direction_1d"] = np.where(
            df["change_1d_krw"] > 0,
            "up_usd_stronger_krw_weaker",
            np.where(df["change_1d_krw"] < 0, "down_usd_weaker_krw_stronger", "flat"),
        )
    else:
        df["direction_1d"] = df["direction_1d"].fillna("")

    df["target_next_rate"] = rate.shift(-1)
    df["target_date"] = df[date_column].shift(-1)

    for column in FACTOR_FALLBACK_COLUMNS:
        if column not in df.columns:
            df[column] = ""
        df[column] = df[column].fillna("").astype(str)

    if "factor_data_status" not in df.columns:
        df["factor_data_status"] = ""
    df["factor_data_status"] = df["factor_data_status"].fillna("").astype(str)

    if "macro_value_status" not in df.columns:
        df["macro_value_status"] = ""
    df["macro_value_status"] = df["macro_value_status"].fillna("").astype(str)

    if "missing_macro_factor_list" not in df.columns:
        df["missing_macro_factor_list"] = ""
    df["missing_macro_factor_list"] = df["missing_macro_factor_list"].fillna("").astype(str)

    return df


def build_future_observation(
    columns: list[str],
    date_column: str,
    rate_column: str,
    future_date: pd.Timestamp,
    predicted_rate: float,
    event_calendar_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    row: dict[str, Any] = {}
    for column in columns:
        row[column] = np.nan

    row[date_column] = pd.Timestamp(future_date).normalize()
    row[rate_column] = float(predicted_rate)

    for column in FACTOR_FALLBACK_COLUMNS:
        if column in columns:
            row[column] = ""

    for column in [
        "usdkrw_spot_source",
        "source_url",
        "month_avg_source",
        "event_list",
        "note",
        "main_factor_group",
    ]:
        if column in columns:
            row[column] = ""

    if "data_quality" in columns:
        row["data_quality"] = "forecast_generated"
    if "macro_value_status" in columns:
        row["macro_value_status"] = "not_loaded"
    if "factor_data_status" in columns:
        row["factor_data_status"] = "forecast_generated"
    if "missing_macro_factor_list" in columns:
        row["missing_macro_factor_list"] = "future_macro_unknown"

    if "year" in columns:
        row["year"] = future_date.year
    if "quarter" in columns:
        row["quarter"] = future_date.quarter
    if "month" in columns:
        row["month"] = future_date.month
    if "day" in columns:
        row["day"] = future_date.day
    if "weekday" in columns:
        row["weekday"] = future_date.day_name()[:3]
    if "iso_week" in columns:
        row["iso_week"] = int(future_date.isocalendar().week)
    if "is_month_start" in columns:
        row["is_month_start"] = int(future_date.is_month_start)
    if "is_month_end" in columns:
        row["is_month_end"] = int(future_date.is_month_end)
    if "is_quarter_end" in columns:
        row["is_quarter_end"] = int(future_date.is_quarter_end)

    event_flags = _event_flags_for_date(future_date, event_calendar_df)
    for key, value in event_flags.items():
        if key in columns:
            row[key] = value
    if "event_count" in columns:
        row["event_count"] = sum(event_flags.values())

    return row


def assemble_model_features(
    feature_df: pd.DataFrame,
    base_feature_columns: list[str],
) -> pd.DataFrame:
    model_df = feature_df[base_feature_columns].copy()
    for column in base_feature_columns:
        model_df[f"{column}_missing"] = model_df[column].isna().astype(float)
    return model_df
