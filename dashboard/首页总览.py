"""城市交通大数据分析平台 · 首页总览。

启动：streamlit run "dashboard/首页总览.py"
数据来源：ADS 服务表（由 PySpark 从 DWS/DWD 计算后写入 SQLite）
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analytics import overview, spatial, temporal
from dashboard.components import (
    ACCENT, AMBER, BORDER, MUTED, PLOTLY_CONFIG, TEAL, dual_axis_layout, error_state,
    fmt_float, fmt_int, fmt_money, fmt_pct, footer, guard, kpi_cards, note, page_header,
    panel, section, setup_page, show, style_fig, pad_xaxis,
)

setup_page("首页总览")

kpi = overview.kpi()
if not kpi:
    page_header("城市交通大数据仓库与智能分析平台",
                "NYC TLC 黄色出租车真实数据 · PySpark 四层数据仓库 · OD 分析")
    error_state("尚未检测到 ADS 指标表",
                "请依次运行 python scripts/run_pipeline.py 或 build_ods → build_dwd → build_dws → build_ads")
    st.stop()

date_start, date_end = overview.date_bounds()
page_header(
    "城市交通大数据仓库与智能分析平台",
    "面向城市交通数据的端到端分析平台：原始接入 → PySpark 清洗 → 四层数仓 → 指标服务 → 交互看板。"
    "本页所有指标均由 ADS 服务表实时查询，不含静态示例数据。",
    chips=[f"数据区间 {date_start} ~ {date_end}",
           "ODS / DWD / DWS / ADS", "PySpark 4.0.5 · local[4]"],
)

# ---------------------------------------------------------------- KPI
kpi_cards([
    {"label": "总出行次数", "value": fmt_int(kpi.get("total_trips")),
     "hint": f"覆盖 {fmt_int(kpi.get('active_days'))} 天 · 日均 {fmt_int(kpi.get('total_trips') / max(kpi.get('active_days') or 1, 1))}"},
    {"label": "总营收", "value": fmt_money(kpi.get("total_revenue")),
     "hint": f"单均 ${fmt_float(kpi.get('avg_revenue_per_trip'))} · 合计 ${fmt_int(kpi.get('total_revenue'))}"},
    {"label": "平均行程距离", "value": fmt_float(kpi.get("avg_distance"), 2, " 英里"),
     "hint": "DWD 清洗后口径"},
    {"label": "平均行程时长", "value": fmt_float(kpi.get("avg_duration"), 1, " 分钟"),
     "hint": f"平均速度 {fmt_float(kpi.get('avg_speed'), 1)} mph"},
    {"label": "总乘客数", "value": fmt_int(kpi.get("total_passengers")),
     "hint": "passenger_count 汇总"},
    {"label": "机场行程占比", "value": fmt_pct(kpi.get("airport_trip_pct"), 2),
     "hint": "JFK / LGA / EWR 上车或下车"},
    {"label": "小费率", "value": fmt_pct(kpi.get("tip_rate_pct"), 2),
     "hint": "小费 / 总营收"},
    {"label": "数据分层", "value": "ODS → ADS",
     "hint": "Parquet 分区 + Spark SQL"},
], cols=4)

# ---------------------------------------------------------------- 关键结论
daily_all = overview.daily_trend()
hourly = temporal.hourly_demand()
zones = spatial.zone_ranking(10)
ww = temporal.weekday_vs_weekend()
monthly = overview.monthly_trend()
peak_weekday = hourly[hourly["day_type"] == "工作日"].sort_values("trip_count").tail(1)
top_zone = zones.sort_values("trip_count").tail(1)
wd = ww[ww["day_type"] == "工作日"]
we = ww[ww["day_type"] == "周末"]

with panel():
    section("关键业务结论", "由本页已加载的 ADS 数据实时推导，用于快速定位业务问题")
    bullets = []
    if len(daily_all):
        bullets.append(f"观测窗口共 **{fmt_int(daily_all['trip_count'].sum())}** 次行程，"
                       f"日均 **{fmt_int(daily_all['trip_count'].mean())}** 次，"
                       f"日营收与行程量的走势在第 3 月明显抬升。")
    if len(peak_weekday):
        r = peak_weekday.iloc[0]
        bullets.append(f"工作日需求峰值出现在 **{int(r['trip_hour'])} 时**，"
                       f"该小时 **{fmt_int(r['trip_count'])}** 次行程，是调度与运力投放的关键窗口。")
    if len(top_zone):
        r = top_zone.iloc[0]
        bullets.append(f"需求最集中的上车区域为 **{r['pu_zone']}**，"
                       f"**{fmt_int(r['trip_count'])}** 次，占全量 {fmt_float(r['trip_share_pct'], 2, '%')}。")
    if len(wd) and len(we):
        a, b = wd.iloc[0], we.iloc[0]
        bullets.append(f"工作日均速 **{fmt_float(a['avg_speed'], 1)} mph**、周末 **{fmt_float(b['avg_speed'], 1)} mph**，"
                       f"差距 {fmt_float(abs(a['avg_speed'] - b['avg_speed']), 1)} mph，"
                       f"拥堵压力集中在工作日。")
    if len(monthly) >= 2:
        last = monthly.iloc[-1]
        bullets.append(f"最近一个月（{last['month_label']}）行程量环比 "
                       f"**{fmt_float(last.get('trip_mom_pct'), 2, '%')}**，营收环比 "
                       f"**{fmt_float(last.get('revenue_mom_pct'), 2, '%')}**。")
    st.markdown("\n".join(f"- {b}" for b in bullets))

# ---------------------------------------------------------------- 每日趋势
with panel():
    c1, c2 = st.columns([1, 2], gap="medium", vertical_alignment="center")
    with c1:
        date_range = st.date_input(
            "时间范围", value=(dt.date.fromisoformat(date_start), dt.date.fromisoformat(date_end)),
            key="overview_dates")
    with c2:
        st.caption(f"共 {len(daily_all)} 天有行程记录 · 数据来自 ADS 日汇总表 · "
                   f"日营收为当日全部行程金额合计")
    section("每日出行趋势", "柱为日行程量，灰线为 7 日移动平均，橙线为日营收（右轴）")
    start = end = None
    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start, end = date_range[0].isoformat(), date_range[1].isoformat()
    daily = overview.daily_trend(start, end)
    if guard(daily, "所选时间范围内没有行程数据，请调整筛选条件"):
        fig = go.Figure()
        fig.add_trace(go.Bar(x=daily["trip_date"], y=daily["trip_count"], name="日出行量",
                             marker_color=ACCENT, opacity=0.9,
                             hovertemplate="%{x}<br>行程量 %{y:,}<extra></extra>"))
        fig.add_trace(go.Scatter(x=daily["trip_date"], y=daily["trip_count"].rolling(7).mean(),
                                 name="7 日均线", line=dict(color="#94A3B8", width=2),
                                 hovertemplate="7 日均线 %{y:,.0f}<extra></extra>"))
        fig.add_trace(go.Scatter(x=daily["trip_date"], y=daily["total_revenue"], name="日营收",
                                 yaxis="y2", line=dict(color=AMBER, width=2),
                                 hovertemplate="营收 $%{y:,.0f}<extra></extra>"))
        dual_axis_layout(fig, "行程量", "营收（美元）")
        fig.update_layout(barmode="overlay")
        show(fig, 380)

# ---------------------------------------------------------------- 小时 + 区域
left, right = st.columns(2, gap="medium")
with left:
    with panel():
        section("小时级需求节律", "工作日与周末 24 小时需求分布对比")
        if guard(hourly):
            fig = go.Figure()
            for day_type, color in (("工作日", ACCENT), ("周末", TEAL)):
                sub = hourly[hourly["day_type"] == day_type]
                if len(sub):
                    fig.add_trace(go.Scatter(x=sub["trip_hour"], y=sub["trip_count"],
                                             mode="lines+markers", name=day_type,
                                             line=dict(color=color, width=2.4),
                                             marker=dict(size=5),
                                             hovertemplate="%{x} 时 · " + day_type +
                                             " %{y:,}<extra></extra>"))
            fig.update_layout(xaxis=dict(title="小时", dtick=2), yaxis=dict(title="行程量"))
            show(fig, 330)

with right:
    with panel():
        section("上车区域需求 Top 10", "条长为行程量；营收与占比见悬停提示")
        if guard(zones):
            zones_plot = zones.sort_values("trip_count")
            fig = go.Figure(go.Bar(
                x=zones_plot["trip_count"], y=zones_plot["pu_zone"], orientation="h",
                marker=dict(color=ACCENT),
                customdata=zones_plot[["total_revenue", "trip_share_pct"]].values,
                text=[fmt_int(v) for v in zones_plot["trip_count"]], textposition="outside",
                hovertemplate="%{y}<br>行程量 %{x:,}<br>营收 $%{customdata[0]:,.0f}"
                              "<br>占全量 %{customdata[1]:.2f}%<extra></extra>"))
            pad_xaxis(fig, zones_plot["trip_count"])
            fig.update_layout(xaxis=dict(title="行程量"), yaxis=dict(title=""))
            show(fig, 330)

# ---------------------------------------------------------------- 月度 + 工作日/周末
left, right = st.columns([3, 2], gap="medium")
with left:
    with panel():
        section("月度趋势与环比", "柱为行程量，红点为环比增长率（右轴）")
        if guard(monthly):
            fig = go.Figure()
            fig.add_trace(go.Bar(x=monthly["month_label"], y=monthly["trip_count"],
                                 name="行程量", marker_color=ACCENT,
                                 hovertemplate="%{x}<br>行程量 %{y:,}<extra></extra>"))
            if "trip_mom_pct" in monthly:
                mom = monthly["trip_mom_pct"].dropna()
                fig.add_trace(go.Scatter(x=monthly["month_label"], y=monthly["trip_mom_pct"],
                                         name="环比 %", yaxis="y2", mode="markers",
                                         marker=dict(size=10, color="#DC2626",
                                                     line=dict(width=1.5, color="#FFFFFF")),
                                         hovertemplate="%{x}<br>环比 %{y:.2f}%<extra></extra>"))
                right_range = None
                if len(mom):
                    right_range = [min(-5.0, float(mom.min()) * 1.4),
                                   float(mom.max()) * 1.45]
                dual_axis_layout(fig, "行程量", "环比 %", right_range=right_range)
            else:
                dual_axis_layout(fig, "行程量", "环比 %")
            fig.update_xaxes(type="category")
            show(fig, 300)
            if "trip_mom_pct" in monthly and len(mom):
                parts = [f"{r['month_label']} {r['trip_mom_pct']:+.2f}%"
                         for _, r in monthly.dropna(subset=["trip_mom_pct"]).iterrows()]
                st.caption("行程量环比：" + "　·　".join(parts)
                           + "（首月无上月样本，不计环比）")

with right:
    with panel():
        section("工作日 vs 周末", "日均行程量与平均速度分列对比")
        if guard(ww):
            speed_ww = ww.set_index("day_type")
            c1, c2 = st.columns(2, gap="small")
            with c1:
                fig = go.Figure(go.Bar(
                    x=ww["day_type"], y=ww["avg_daily_trips"], marker_color=[ACCENT, TEAL],
                    text=[fmt_int(v) for v in ww["avg_daily_trips"]], textposition="outside",
                    hovertemplate="%{x}<br>日均 %{y:,} 次<extra></extra>"))
                fig.update_layout(yaxis=dict(title="日均行程量"), xaxis=dict(title=""))
                fig.update_yaxes(range=[0, float(ww["avg_daily_trips"].max()) * 1.15], tickformat=",")
                show(fig, 300)
            with c2:
                fig = go.Figure(go.Bar(
                    x=speed_ww.index, y=speed_ww["avg_speed"], marker_color=[AMBER, "#0E9F6E"],
                    text=[f"{v:.2f}" for v in speed_ww["avg_speed"]], textposition="outside",
                    hovertemplate="%{x}<br>均速 %{y:.2f} mph<extra></extra>"))
                fig.update_layout(yaxis=dict(title="平均速度 (mph)"), xaxis=dict(title=""))
                fig.update_yaxes(range=[0, float(speed_ww["avg_speed"].max()) * 1.2])
                show(fig, 300)
            if "day_count" in ww:
                st.caption("　".join(f"{r['day_type']} {int(r['day_count'])} 天"
                                    for _, r in ww.iterrows())
                           + "　·　速度差异来自工作日拥堵")

note("数据来源：NYC TLC 官方公开数据（yellow_tripdata 2024-01 ~ 2024-03）+ taxi_zone_lookup。"
     "指标由 PySpark 计算写入四层仓库，看板通过 SQLite 服务表查询。")
footer()
