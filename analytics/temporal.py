"""时间维度分析：小时需求、时段结构、热力图、工作日/周末对比。"""
from __future__ import annotations

import pandas as pd

from monitoring.task_log import read_table


def hourly_demand(day_type: str | None = None) -> pd.DataFrame:
    df = read_table("ads_hourly_demand")
    if df.empty:
        return df
    if day_type and day_type != "全部":
        df = df[df["day_type"] == day_type]
    return df.sort_values(["day_type", "trip_hour"]).reset_index(drop=True)


def peak_periods() -> pd.DataFrame:
    df = read_table("ads_peak_periods")
    return df.sort_values("trip_count", ascending=False).reset_index(drop=True)


def demand_heatmap() -> pd.DataFrame:
    df = read_table("ads_demand_heatmap")
    if df.empty:
        return df
    return df.pivot_table(index="weekday_name", columns="trip_hour",
                          values="trip_count", aggfunc="sum")


def weekday_vs_weekend() -> pd.DataFrame:
    return read_table("ads_weekday_vs_weekend")


def peak_hours(top_n: int = 5) -> pd.DataFrame:
    """每小时需求 Top N（合并工作日/周末）。"""
    df = read_table("ads_hourly_demand")
    if df.empty:
        return df
    agg = df.groupby("trip_hour", as_index=False)["trip_count"].sum()
    return agg.sort_values("trip_count", ascending=False).head(top_n).reset_index(drop=True)


def monthly_detail() -> pd.DataFrame:
    df = read_table("ads_monthly_trend")
    if df.empty:
        return df
    return df.sort_values("month_label").reset_index(drop=True)
