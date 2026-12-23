"""空间维度分析：区域需求排名、行政区流向、热门 OD 线路。"""
from __future__ import annotations

import pandas as pd

from monitoring.task_log import read_table


def zone_ranking(top_n: int = 20, borough: str | None = None) -> pd.DataFrame:
    df = read_table("ads_zone_ranking")
    if df.empty:
        return df
    if borough and borough != "全部":
        df = df[df["pu_borough"] == borough]
    return df.head(top_n).reset_index(drop=True)


def borough_list() -> list[str]:
    df = read_table("ads_zone_ranking")
    if df.empty:
        return []
    return ["全部"] + sorted(df["pu_borough"].dropna().unique().tolist())


def borough_flow() -> pd.DataFrame:
    df = read_table("ads_borough_flow")
    if df.empty:
        return df
    return df.sort_values("trip_count", ascending=False).reset_index(drop=True)


def borough_flow_matrix() -> pd.DataFrame:
    df = read_table("ads_borough_flow")
    if df.empty:
        return df
    return df.pivot_table(index="pu_borough", columns="do_borough",
                          values="trip_count", aggfunc="sum", fill_value=0)


def top_routes(top_n: int = 15) -> pd.DataFrame:
    df = read_table("ads_top_routes")
    if df.empty:
        return df
    return df.head(top_n).reset_index(drop=True)


def zone_treemap_data() -> pd.DataFrame:
    """行政区 × 区域的层级数据，供 Plotly treemap 使用。"""
    df = read_table("ads_zone_ranking")
    if df.empty:
        return df
    return df.groupby(["pu_borough", "pu_zone"], as_index=False)["trip_count"].sum()
