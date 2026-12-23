"""总览分析：KPI、日趋势、月趋势（从 ADS 服务表读取真实数据）。"""
from __future__ import annotations

import pandas as pd

from monitoring.task_log import read_table

KPI_FIELDS = {
    "total_trips": "总出行次数",
    "total_revenue": "总营收（美元）",
    "avg_revenue_per_trip": "单均收入（美元）",
    "avg_distance": "平均行程距离（英里）",
    "avg_duration": "平均行程时长（分钟）",
    "avg_speed": "平均行程速度（英里/小时）",
    "total_passengers": "总乘客数",
    "airport_trip_pct": "机场行程占比（%）",
    "tip_rate_pct": "小费率（%）",
}


def kpi() -> dict:
    df = read_table("ads_kpi_overview")
    if df.empty:
        return {}
    return df.iloc[0].to_dict()


def daily_trend(date_from: str | None = None, date_to: str | None = None) -> pd.DataFrame:
    df = read_table("ads_daily_trend")
    if df.empty:
        return df
    df["trip_date"] = pd.to_datetime(df["trip_date"])
    if date_from:
        df = df[df["trip_date"] >= pd.Timestamp(date_from)]
    if date_to:
        df = df[df["trip_date"] <= pd.Timestamp(date_to)]
    return df.sort_values("trip_date").reset_index(drop=True)


def monthly_trend() -> pd.DataFrame:
    df = read_table("ads_monthly_trend")
    if df.empty:
        return df
    return df.sort_values("month_label").reset_index(drop=True)


def date_bounds() -> tuple[str, str]:
    df = read_table("ads_daily_trend")
    if df.empty:
        return "", ""
    dates = pd.to_datetime(df["trip_date"])
    return dates.min().date().isoformat(), dates.max().date().isoformat()
