"""城市交通大数据分析平台 · 首页总览。

启动：streamlit run "dashboard/首页总览.py"
数据来源：ADS 服务表（由 PySpark 从 DWS/DWD 计算后写入 SQLite）
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plotly.graph_objects as go
import streamlit as st

from analytics import overview, spatial, temporal
from dashboard.components import (
    PLOTLY_CONFIG, fmt_float, fmt_int, fmt_money, guard, hero, kpi_cards, note,
    section, setup_page, style_fig,
)

setup_page("首页总览")

kpi = overview.kpi()
if not kpi:
    hero("城市交通大数据仓库与智能分析平台",
         "NYC TLC 黄色出租车真实数据 · PySpark 四层数据仓库 · OD 分析 · 实时看板")
    st.error("尚未检测到 ADS 指标表。请依次运行：`python scripts/run_pipeline.py` 或 "
             "`python -m spark.jobs.build_ods` → `build_dwd` → `build_dws` → `build_ads`。")
    st.stop()

date_start, date_end = overview.date_bounds()
hero("城市交通大数据仓库与智能分析平台",
     f"数据区间 <b>{date_start} ~ {date_end}</b>　·　ODS/DWD/DWS/ADS 四层仓库　·　"
     f"PySpark {st.session_state.get('spark_note', '4.0.5')} 分布式计算　·　全部指标来自真实数据查询")

# ---------------------------------------------------------------- KPI
kpi_cards([
    {"label": "总出行次数", "value": fmt_int(kpi.get("total_trips")),
     "hint": f"覆盖 {fmt_int(kpi.get('active_days'))} 天"},
    {"label": "总营收", "value": fmt_money(kpi.get("total_revenue")),
     "hint": f"单均 ${fmt_float(kpi.get('avg_revenue_per_trip'))} · 合计 ${fmt_int(kpi.get('total_revenue'))}"},
    {"label": "平均行程距离", "value": fmt_float(kpi.get("avg_distance"), 2, " 英里"),
     "hint": "DWD 清洗后口径"},
    {"label": "平均行程时长", "value": fmt_float(kpi.get("avg_duration"), 1, " 分钟"),
     "hint": f"平均速度 {fmt_float(kpi.get('avg_speed'), 1)} mph"},
    {"label": "总乘客数", "value": fmt_int(kpi.get("total_passengers")),
     "hint": "passenger_count 汇总"},
    {"label": "机场行程占比", "value": fmt_float(kpi.get("airport_trip_pct"), 2, "%"),
     "hint": "JFK / LGA / EWR"},
    {"label": "小费率", "value": fmt_float(kpi.get("tip_rate_pct"), 2, "%"),
     "hint": "小费 / 总营收"},
    {"label": "数据分层", "value": "ODS→ADS", "hint": "Parquet + Spark SQL"},
])

st.write("")

# ---------------------------------------------------------------- 趋势
col_filter, _ = st.columns([2, 2])
with col_filter:
    date_range = st.date_input("时间范围筛选", value=(
        __import__("datetime").date.fromisoformat(date_start),
        __import__("datetime").date.fromisoformat(date_end),
    ), key="overview_dates")

start = end = None
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start, end = date_range[0].isoformat(), date_range[1].isoformat()

daily = overview.daily_trend(start, end)
section("每日出行趋势", "左轴为行程量，右轴为日营收；灰线为 7 日移动平均")
if guard(daily):
    fig = go.Figure()
    fig.add_trace(go.Bar(x=daily["trip_date"], y=daily["trip_count"], name="日出行量",
                         marker_color="#1F6FEB", opacity=0.85))
    fig.add_trace(go.Scatter(x=daily["trip_date"], y=daily["trip_count"].rolling(7).mean(),
                             name="7 日均线", line=dict(color="#94A3B8", width=2)))
    fig.add_trace(go.Scatter(x=daily["trip_date"], y=daily["total_revenue"], name="日营收",
                             yaxis="y2", line=dict(color="#F59E0B", width=2)))
    fig.update_layout(yaxis=dict(title="行程量"),
                      yaxis2=dict(title="营收（美元）", overlaying="y", side="right",
                                  showgrid=False))
    st.plotly_chart(style_fig(fig, 400), use_container_width=True, config=PLOTLY_CONFIG)

# ---------------------------------------------------------------- 小时 + 区域
left, right = st.columns(2)
with left:
    section("小时级需求节律", "工作日与周末的 24 小时出行分布对比")
    hourly = temporal.hourly_demand()
    if guard(hourly):
        fig = go.Figure()
        for day_type, color in (("工作日", "#1F6FEB"), ("周末", "#0EA5A4")):
            sub = hourly[hourly["day_type"] == day_type]
            if len(sub):
                fig.add_trace(go.Scatter(x=sub["trip_hour"], y=sub["trip_count"],
                                         mode="lines+markers", name=day_type,
                                         line=dict(color=color, width=2)))
        fig.update_layout(xaxis=dict(title="小时", dtick=2), yaxis=dict(title="行程量"))
        st.plotly_chart(style_fig(fig, 360), use_container_width=True, config=PLOTLY_CONFIG)

with right:
    section("上车区域需求 Top 10", "按上车区域统计行程量")
    zones = spatial.zone_ranking(10)
    if guard(zones):
        zones = zones.sort_values("trip_count")
        fig = go.Figure(go.Bar(x=zones["trip_count"], y=zones["pu_zone"], orientation="h",
                               marker_color="#0EA5A4",
                               text=zones["trip_count"], textposition="outside"))
        fig.update_layout(xaxis=dict(title="行程量"), yaxis=dict(title=""))
        st.plotly_chart(style_fig(fig, 360), use_container_width=True, config=PLOTLY_CONFIG)

# ---------------------------------------------------------------- 月度 + 工作日/周末
left, right = st.columns([3, 2])
with left:
    section("月度趋势与环比", "行程量（柱）与环比增长率（折线）")
    monthly = overview.monthly_trend()
    if guard(monthly):
        fig = go.Figure()
        fig.add_trace(go.Bar(x=monthly["month_label"], y=monthly["trip_count"],
                             name="行程量", marker_color="#1F6FEB"))
        if "trip_mom_pct" in monthly:
            fig.add_trace(go.Scatter(x=monthly["month_label"], y=monthly["trip_mom_pct"],
                                     name="环比 %", yaxis="y2", mode="lines+markers",
                                     line=dict(color="#EF4444", width=2)))
        fig.update_layout(yaxis=dict(title="行程量"),
                          yaxis2=dict(title="环比 %", overlaying="y", side="right",
                                      showgrid=False))
        st.plotly_chart(style_fig(fig, 340), use_container_width=True, config=PLOTLY_CONFIG)

with right:
    section("工作日 vs 周末", "日均行程量与平均速度")
    ww = temporal.weekday_vs_weekend()
    if guard(ww):
        fig = go.Figure()
        fig.add_trace(go.Bar(x=ww["day_type"], y=ww["avg_daily_trips"], name="日均行程量",
                             marker_color=["#1F6FEB", "#F59E0B"]))
        fig.add_trace(go.Scatter(x=ww["day_type"], y=ww["avg_speed"], name="平均速度(mph)",
                                 mode="markers+lines", yaxis="y2",
                                 marker=dict(size=12, color="#0EA5A4")))
        fig.update_layout(yaxis=dict(title="日均行程量"),
                          yaxis2=dict(title="mph", overlaying="y", side="right",
                                      showgrid=False))
        st.plotly_chart(style_fig(fig, 340), use_container_width=True, config=PLOTLY_CONFIG)

note("数据来源：NYC TLC 官方公开数据（yellow_tripdata 2024-01 ~ 2024-03）+ taxi_zone_lookup。"
     "指标由 PySpark 计算并写入四层仓库，看板通过 SQLite 服务表查询，不含任何静态示例数据。")
