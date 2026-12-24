"""页面 5：时空分析（热力图、区域排名、行政区流向、热门线路）。"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import overview, spatial, temporal
from dashboard.components import (
    AMBER, fmt_float, fmt_int, footer, guard, note, pad_xaxis, page_header, panel, section,
    setup_page, show, table,
)

setup_page("时空分析", "🗺️")
page_header("时空分析",
            "周 × 小时需求热力图 · 区域需求排名 · 行政区流向矩阵 · 热门 OD 线路，"
            "用于定位运力供需失衡的时段与区域。",
            chips=["区域维表 broadcast join", "ADS 热力 / 流向 / 线路表"])

date_start, date_end = overview.date_bounds()

with panel():
    section("分析范围筛选", "筛选条件作用于区域排名；热力图与流向矩阵为全量 ADS 结果")
    c1, c2, c3 = st.columns([1, 1, 1], gap="medium")
    with c1:
        dates = st.date_input("日期范围", value=(
            dt.date.fromisoformat(date_start or "2024-01-01"),
            dt.date.fromisoformat(date_end or "2024-03-31"),
        ), key="spatial_dates")
    with c2:
        day_type = st.selectbox("日类型", ["全部", "工作日", "周末"])
    with c3:
        borough = st.selectbox("上车行政区", spatial.borough_list() or ["全部"])
    st.caption(f"当前筛选：{day_type} · {borough} · 数据区间 {date_start} ~ {date_end}")

with panel():
    section("周 × 小时需求热力图", "颜色越深表示该时段出行需求越集中（数据来自 ADS 热力表）")
    heat = temporal.demand_heatmap()
    if guard(heat):
        order = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        heat = heat.reindex([d for d in order if d in heat.index])
        fig = px.imshow(heat, aspect="auto", color_continuous_scale="Blues",
                        labels=dict(x="小时", y="星期", color="行程量"))
        fig.update_layout(
            coloraxis_colorbar=dict(title="行程量", thickness=10, outlinewidth=0,
                                    tickfont=dict(size=11)),
            xaxis=dict(dtick=2, title="小时"),
            yaxis=dict(title=""),
        )
        fig.update_traces(hovertemplate="%{y} %{x} 时<br>行程量 %{z:,}<extra></extra>")
        show(fig, 340)

left, right = st.columns([3, 2], gap="medium")
with left:
    with panel():
        section("上车区域需求排名 Top 20", "条长为行程量，条色深浅为营收（右侧色标），悬停可看占比")
        zones = spatial.zone_ranking(20, borough)
        if guard(zones):
            z = zones.sort_values("trip_count")
            fig = go.Figure(go.Bar(
                x=z["trip_count"], y=z["pu_zone"], orientation="h",
                marker=dict(color=z["total_revenue"], colorscale="Teal", showscale=True,
                            colorbar=dict(title="营收", thickness=10, outlinewidth=0,
                                          tickfont=dict(size=10), len=0.86, x=1.008)),
                customdata=z[["total_revenue", "trip_share_pct"]].values,
                text=[fmt_int(v) for v in z["trip_count"]], textposition="outside",
                hovertemplate="%{y}<br>行程量 %{x:,}<br>营收 $%{customdata[0]:,.0f}"
                              "<br>占全量 %{customdata[1]:.2f}%<extra></extra>"))
            pad_xaxis(fig, z["trip_count"])
            fig.update_layout(xaxis=dict(title="行程量"), yaxis=dict(title=""),
                              margin=dict(r=58))
            show(fig, 470)

with right:
    with panel():
        section("时段需求结构", "五个时段的行程量排序（占比见悬停提示）")
        peaks = temporal.peak_periods()
        if guard(peaks):
            p = peaks.sort_values("trip_count")
            fig = go.Figure(go.Bar(
                x=p["trip_count"], y=p["time_period"], orientation="h",
                marker=dict(color=p["trip_count"], colorscale="Blues", showscale=False),
                hovertemplate="%{y}<br>行程量 %{x:,}<extra></extra>"))
            fig.update_layout(xaxis=dict(title="行程量"), yaxis=dict(title=""))
            show(fig, 260)
            top = peaks.sort_values("trip_count").iloc[-1]
            st.caption(f"需求最高时段：{top['time_period']}，占全量 "
                       f"{fmt_float(top['trip_share_pct'], 2, '%')}")

    with panel():
        section("工作日 vs 周末均速", "平均行程速度对比")
        ww = temporal.weekday_vs_weekend()
        if guard(ww):
            fig = go.Figure(go.Bar(
                x=ww["day_type"], y=ww["avg_speed"], marker_color=["#2563EB", AMBER],
                text=[f"{v:.2f}" for v in ww["avg_speed"]], textposition="outside",
                hovertemplate="%{x}<br>均速 %{y:.2f} mph<extra></extra>"))
            fig.update_layout(yaxis=dict(title="mph"), xaxis=dict(title=""))
            show(fig, 220)

with panel():
    section("行政区出行流向矩阵", "行为上车行政区，列为下车行政区，数值为行程量")
    matrix = spatial.borough_flow_matrix()
    if guard(matrix):
        fig = px.imshow(matrix, text_auto=".2s", aspect="auto", color_continuous_scale="YlGnBu",
                        labels=dict(x="下车行政区", y="上车行政区", color="行程量"))
        fig.update_layout(coloraxis_colorbar=dict(title="行程量", thickness=10,
                                                  outlinewidth=0, tickfont=dict(size=11)),
                          xaxis=dict(title="下车行政区"), yaxis=dict(title=""))
        show(fig, 340)

with panel():
    section("热门 OD 线路 Top 15", "上车区 → 下车区组合的需求与效率指标")
    routes = spatial.top_routes(15)
    if guard(routes):
        show_df = routes.copy()
        show_df.columns = ["上车区域", "上车区", "下车区域", "下车区", "行程量",
                           "平均时长(分钟)", "平均距离(英里)", "平均客单价(美元)", "平均速度(mph)"]
        table(show_df, height=340, column_config={
            "行程量": st.column_config.NumberColumn("行程量", format="%d"),
            "平均时长(分钟)": st.column_config.NumberColumn("平均时长(分钟)", format="%.1f"),
            "平均距离(英里)": st.column_config.NumberColumn("平均距离(英里)", format="%.2f"),
            "平均客单价(美元)": st.column_config.NumberColumn("平均客单价(美元)", format="$%.2f"),
            "平均速度(mph)": st.column_config.NumberColumn("平均速度(mph)", format="%.2f"),
        })

note("区域与行政区名称来自官方 <b>taxi_zone_lookup.csv</b>，通过 PySpark broadcast join 关联，"
     "避免小表 shuffle 开销。")
footer()
