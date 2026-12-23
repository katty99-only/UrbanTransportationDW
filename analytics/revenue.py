"""收入与结构分析：支付方式、距离分布、营收趋势、小费结构。"""
from __future__ import annotations

import pandas as pd

from monitoring.task_log import read_table


def payment_mix() -> pd.DataFrame:
    return read_table("ads_payment_mix")


def distance_distribution() -> pd.DataFrame:
    df = read_table("ads_distance_distribution")
    if df.empty:
        return df
    order = ["0-1 mi", "1-3 mi", "3-5 mi", "5-10 mi", "10-20 mi", "20+ mi"]
    df["order"] = df["distance_bucket"].map({b: i for i, b in enumerate(order)}).fillna(99)
    return df.sort_values("order").drop(columns="order").reset_index(drop=True)


def revenue_trend(date_from: str | None = None, date_to: str | None = None) -> pd.DataFrame:
    df = read_table("ads_daily_trend")
    if df.empty:
        return df
    df["trip_date"] = pd.to_datetime(df["trip_date"])
    if date_from:
        df = df[df["trip_date"] >= pd.Timestamp(date_from)]
    if date_to:
        df = df[df["trip_date"] <= pd.Timestamp(date_to)]
    return df.sort_values("trip_date").reset_index(drop=True)


def kpi_tip_rate() -> float:
    df = read_table("ads_kpi_overview")
    if df.empty:
        return 0.0
    return float(df.iloc[0].get("tip_rate_pct", 0) or 0)


def monthly_revenue() -> pd.DataFrame:
    df = read_table("ads_monthly_trend")
    return df.sort_values("month_label") if not df.empty else df
