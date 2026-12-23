"""页面 5：时空分析（热力图、区域排名、行政区流向、热门线路）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import overview, spatial, temporal
from dashboard.components import PLOTLY_CONFIG, fmt_int, guard, hero, note, section, setup_page, style_fig

setup_page("时空分析", "🗺️")
hero("时空分析", "周 × 小时需求热力图 · 区域需求排名 · 行政区流向矩阵 · 热门 OD 线路")

date_start, date_end = overview.date_bounds()
left, mid, right = st.columns([2, 2, 2])
with left:
    dates = st.date_input("日期范围", value=(
        __import__("datetime").date.fromisoformat(date_start or "2024-01-01"),
        __import__("datetime").date.fromisoformat(date_end or "2024-03-31"),
    ), key="spatial_dates")
with mid:
    day_type = st.selectbox("日类型", ["全部", "工作日", "周末"])
with right:
    borough = st.selectbox("上车行政区", spatial.borough_list() or ["全部"])

section("周 × 小时需求热力图", "颜色越深表示该时段出行需求越集中（数据来自 ADS 热力表）")
heat = temporal.demand_heatmap()
if guard(heat):
    order = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    heat = heat.reindex([d for d in order if d in heat.index])
    fig = px.imshow(heat, aspect="auto", color_continuous_scale="Blues",
                    labels=dict(x="小时", y="星期", color="行程量"))
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10),
                      font=dict(family="Microsoft YaHei", size=12),
                      coloraxis_colorbar=dict(title="行程量"))
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)

left, right = st.columns([3, 2])
with left:
    section("上车区域需求排名 Top 20", "支持按行政区筛选，条长为行程量，颜色为营收")
    zones = spatial.zone_ranking(20, borough)
    if guard(zones):
        fig = go.Figure(go.Bar(
            x=zones["trip_count"], y=zones["pu_zone"], orientation="h",
            marker=dict(color=zones["total_revenue"], colorscale="Teal",
                        colorbar=dict(title="营收(美元)")),
            text=[fmt_int(v) for v in zones["trip_count"]], textposition="outside"))
        fig.update_layout(height=480, margin=dict(l=10, r=30, t=10, b=10),
                          xaxis=dict(title="行程量"), yaxis=dict(title="", autorange="reversed"),
                          font=dict(family="Microsoft YaHei", size=11))
        st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)

with right:
    section("时段需求结构", "五个时段的行程量与占比")
    peaks = temporal.peak_periods()
    if guard(peaks):
        fig = go.Figure(go.Pie(labels=peaks["time_period"], values=peaks["trip_count"],
                               hole=0.55, textinfo="label+percent"))
        fig.update_layout(height=330, margin=dict(l=10, r=10, t=10, b=10),
                          font=dict(family="Microsoft YaHei", size=12))
        st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)

    section("工作日 vs 周末速度", "平均行程速度对比")
    ww = temporal.weekday_vs_weekend()
    if guard(ww):
        fig = go.Figure(go.Bar(x=ww["day_type"], y=ww["avg_speed"],
                               marker_color=["#1F6FEB", "#F59E0B"],
                               text=ww["avg_speed"], textposition="outside"))
        fig.update_layout(height=240, margin=dict(l=10, r=10, t=10, b=10),
                          yaxis=dict(title="mph"), xaxis=dict(title=""))
        st.plotly_chart(style_fig(fig, 240), use_container_width=True, config=PLOTLY_CONFIG)

section("行政区出行流向矩阵", "行为上车行政区，列为下车行政区，数值为行程量")
matrix = spatial.borough_flow_matrix()
if guard(matrix):
    fig = px.imshow(matrix, text_auto=".2s", aspect="auto", color_continuous_scale="YlGnBu",
                    labels=dict(x="下车行政区", y="上车行政区", color="行程量"))
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=20, b=10),
                      font=dict(family="Microsoft YaHei", size=12))
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)

section("热门 OD 线路 Top 15", "上车区 → 下车区组合的需求与效率指标")
routes = spatial.top_routes(15)
if guard(routes):
    show = routes.copy()
    show.columns = ["上车区域", "上车区", "下车区域", "下车区", "行程量",
                    "平均时长(分钟)", "平均距离(英里)", "平均客单价(美元)", "平均速度(mph)"]
    st.dataframe(show, use_container_width=True, hide_index=True)

note("区域与行政区名称来自官方 taxi_zone_lookup.csv，通过 PySpark broadcast join 关联，"
     "避免小表 shuffle 开销。")
