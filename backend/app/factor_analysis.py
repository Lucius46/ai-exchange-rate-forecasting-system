from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd

PIE_CATEGORIES = [
    "Technical Trend",
    "Momentum",
    "Volatility",
    "Event",
    "Macro Missing",
    "Rate Direction",
    "Other",
]

FACTOR_COLUMNS = [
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


def _contains_any(value: str, keywords: list[str]) -> bool:
    return any(keyword in value for keyword in keywords)


def categorize_factor_signal(column_name: str, raw_value: Any) -> str:
    value = str(raw_value or "").strip().lower()
    column_name = column_name.lower()
    if not value:
        return "Other"

    if "missing" in value or "not_loaded" in value or "macro" in value and "missing" in value:
        return "Macro Missing"
    if "event" in column_name or _contains_any(
        value,
        ["fomc", "cpi", "bok", "event", "meeting", "release"],
    ):
        return "Event"
    if "technical" in column_name or _contains_any(
        value,
        ["technical", "moving average", "ma", "trend", "breakout", "zscore"],
    ):
        return "Technical Trend"
    if "momentum" in column_name or _contains_any(
        value,
        ["momentum", "accelerat", "reversal", "follow-through"],
    ):
        return "Momentum"
    if "volatility" in column_name or _contains_any(
        value,
        ["volatility", "volatile", "vix", "swing", "dispersion"],
    ):
        return "Volatility"
    if "direction" in column_name or _contains_any(
        value,
        ["stronger", "weaker", "up", "down", "direction", "bullish", "bearish"],
    ):
        return "Rate Direction"
    return "Other"


def build_factor_summary_table(
    factor_library_df: pd.DataFrame,
    factor_priority_df: pd.DataFrame,
) -> dict[str, list[dict[str, Any]]]:
    category_priority = []
    if not factor_library_df.empty and {"category", "importance"} <= set(factor_library_df.columns):
        category_priority = (
            factor_library_df.groupby(["category", "importance"], dropna=False)
            .size()
            .reset_index(name="factor_count")
            .sort_values(["category", "factor_count"], ascending=[True, False])
            .to_dict(orient="records")
        )

    priority_summary = []
    if not factor_priority_df.empty and "level" in factor_priority_df.columns:
        priority_summary = (
            factor_priority_df.groupby("level", dropna=False)
            .size()
            .reset_index(name="feature_count")
            .to_dict(orient="records")
        )

    return {
        "category_priority_breakdown": category_priority,
        "priority_overview": priority_summary,
    }


def calculate_factor_distribution(
    df: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
    date_column: str = "date",
) -> list[dict[str, Any]]:
    scoped_df = df.copy()
    if start_date:
        scoped_df = scoped_df[scoped_df[date_column] >= pd.to_datetime(start_date)]
    if end_date:
        scoped_df = scoped_df[scoped_df[date_column] <= pd.to_datetime(end_date)]

    counts: Counter[str] = Counter({category: 0 for category in PIE_CATEGORIES})

    for _, row in scoped_df.iterrows():
        for column in FACTOR_COLUMNS:
            value = str(row.get(column, "") or "").strip()
            if not value:
                continue
            if column == "factor_tags":
                tags = [
                    tag.strip()
                    for raw_part in value.replace("|", ",").replace(";", ",").split(",")
                    for tag in [raw_part]
                    if tag.strip()
                ]
                for tag in tags:
                    counts[categorize_factor_signal(column, tag)] += 1
            else:
                counts[categorize_factor_signal(column, value)] += 1

        macro_status = " ".join(
            [
                str(row.get("macro_value_status", "") or ""),
                str(row.get("factor_data_status", "") or ""),
                str(row.get("missing_macro_factor_list", "") or ""),
            ]
        ).lower()
        if "missing" in macro_status or "not_loaded" in macro_status:
            counts["Macro Missing"] += 1

    total = sum(counts.values())
    if total == 0:
        return [{"category": category, "count": 0, "percentage": 0.0} for category in PIE_CATEGORIES]

    return [
        {
            "category": category,
            "count": int(counts[category]),
            "percentage": round((counts[category] / total) * 100.0, 2),
        }
        for category in PIE_CATEGORIES
    ]
