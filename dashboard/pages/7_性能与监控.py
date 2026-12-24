"""页面 7：性能与监控（Pandas vs PySpark 实测对比、任务耗时、运行环境）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plotly.graph_objects as go
import pandas as pd
import psutil
import streamlit as st

from dashboard import data
from dashboard.components import (
    ACCENT, AMBER, TEAL, dt_short, fmt_int, footer, guard, kpi_cards, note, pad_xaxis,
    page_header, panel, section, setup_page, show, table,
)

setup_page("性能与监控", "📈")
page_header("性能与监控",
            "同一聚合任务在 Pandas 与 PySpark 上的实测耗时、内存峰值，以及各数据层任务的实际执行时长。"
            "所有数字均为本机真实测量。",
            chips=["每规模每引擎 3 次", "psutil 内存采样", "local[4] 单机"])

perf = data.performance()
if not guard(perf, "尚未运行性能基准，请执行 python scripts/run_performance.py"):
    footer()
    st.stop()

prep = perf.copy()
prep["peak_memory_mb"] = (prep["peak_memory_mb"] / 2 ** 20).round(0)
# 统计口径与 docs/performance_report.md 一致：耗时取 3 次中位数（抗冷启动离群），内存取 3 次峰值最大值
summary = prep.groupby(["engine", "scale_rows"], as_index=False).agg(
    duration=("duration_sec", "median"), memory=("peak_memory_mb", "max"))

scales = sorted(summary["scale_rows"].unique().tolist())
first_scale = scales[0]
first = summary[summary["scale_rows"] == first_scale]
pd_row = first[first["engine"] == "pandas"]
sp_row = first[first["engine"] == "pyspark"]
ratio = None
if len(pd_row) and len(sp_row):
    ratio = float(sp_row["duration"].iloc[0]) / max(float(pd_row["duration"].iloc[0]), 1e-9)

kpi_cards([
    {"label": "Pandas 耗时",
     "value": f"{pd_row['duration'].iloc[0]:.2f} s" if len(pd_row) else "—",
     "hint": (f"{fmt_int(first_scale)} 行 · 3 次中位数 · 峰值内存 "
              f"{fmt_int(pd_row['memory'].iloc[0])} MB") if len(pd_row) else "无数据"},
    {"label": "PySpark 耗时",
     "value": f"{sp_row['duration'].iloc[0]:.2f} s" if len(sp_row) else "—",
     "hint": (f"{fmt_int(first_scale)} 行 · 3 次中位数 · 峰值内存 "
              f"{fmt_int(sp_row['memory'].iloc[0])} MB") if len(sp_row) else "无数据"},
    {"label": "倍数（PySpark / Pandas）", "value": f"{ratio:.2f}×" if ratio else "—",
     "hint": "小数据下 Spark 固定开销占主导"},
    {"label": "测试规模", "value": f"{len(scales)} 档",
     "hint": " / ".join(fmt_int(s) for s in scales)},
])

with panel():
    section("性能基准明细", "同一业务聚合（按小时统计行程量与营收）在两种引擎上的逐次测量")
    show_df = prep[["engine", "scenario", "scale_rows", "duration_sec", "peak_memory_mb",
                    "repeat_idx", "measured_at"]].copy()
    show_df["engine"] = show_df["engine"].map(lambda s: "Pandas" if s == "pandas" else "PySpark")
    show_df["measured_at"] = dt_short(show_df["measured_at"])
    show_df.columns = ["引擎", "测试场景", "数据规模(行)", "耗时(s)", "内存峰值(MB)",
                       "第几次", "测量时间"]
    table(show_df, height=300, column_config={
        "数据规模(行)": st.column_config.NumberColumn("数据规模(行)", format="%d"),
        "耗时(s)": st.column_config.NumberColumn("耗时(s)", format="%.2f"),
        "内存峰值(MB)": st.column_config.NumberColumn("内存峰值(MB)", format="%d"),
    })

left, right = st.columns(2, gap="medium")
with left:
    with panel():
        section("耗时对比", "同一规模 3 次运行的中位数，抗冷启动离群")
        fig = go.Figure()
        for engine, color, label in (("pandas", AMBER, "Pandas"), ("pyspark", ACCENT, "PySpark")):
            sub = summary[summary["engine"] == engine]
            if len(sub):
                fig.add_trace(go.Bar(
                    x=[fmt_int(v) for v in sub["scale_rows"]], y=sub["duration"],
                    name=label, marker_color=color,
                    text=[f"{v:.2f}" for v in sub["duration"]], textposition="outside",
                    hovertemplate="%{x} 行<br>" + label + " %{y:.2f} s<extra></extra>"))
        fig.update_layout(barmode="group", xaxis=dict(title="数据规模（行）"),
                          yaxis=dict(title="中位数耗时（秒）"))
        show(fig, 320)

with right:
    with panel():
        section("内存峰值对比", "进程树 RSS 峰值，3 次运行取最大值")
        fig = go.Figure()
        for engine, color, label in (("pandas", AMBER, "Pandas"), ("pyspark", ACCENT, "PySpark")):
            sub = summary[summary["engine"] == engine]
            if len(sub):
                fig.add_trace(go.Bar(
                    x=[fmt_int(v) for v in sub["scale_rows"]], y=sub["memory"],
                    name=label, marker_color=color,
                    text=[fmt_int(v) for v in sub["memory"]], textposition="outside",
                    hovertemplate="%{x} 行<br>" + label + " %{y:,} MB<extra></extra>"))
        fig.update_layout(barmode="group", xaxis=dict(title="数据规模（行）"),
                          yaxis=dict(title="内存峰值（MB）"))
        show(fig, 320)

piv = summary.pivot(index="scale_rows", columns="engine", values="duration")
if {"pandas", "pyspark"} <= set(piv.columns):
    with panel():
        section("倍率与一致性", "两引擎行数完全一致，差异只体现在耗时与内存")
        ratio_df = pd.DataFrame({
            "数据规模(行)": [int(v) for v in piv.index],
            "Pandas 中位数(s)": [round(float(v), 2) for v in piv["pandas"]],
            "PySpark 中位数(s)": [round(float(v), 2) for v in piv["pyspark"]],
            "倍率(PySpark / Pandas)": [round(float(a) / float(b), 2)
                                      for a, b in zip(piv["pyspark"], piv["pandas"])],
        })
        table(ratio_df, column_config={
            "数据规模(行)": st.column_config.NumberColumn("数据规模(行)", format="%d"),
            "Pandas 中位数(s)": st.column_config.NumberColumn("Pandas 中位数(s)", format="%.2f"),
            "PySpark 中位数(s)": st.column_config.NumberColumn("PySpark 中位数(s)", format="%.2f"),
            "倍率(PySpark / Pandas)": st.column_config.NumberColumn(
                "倍率(PySpark / Pandas)", format="%.2f"),
        })

with panel():
    section("任务执行耗时", "各数据层构建任务的最近一次耗时")
    tasks = data.tasks()
    if guard(tasks):
        last = tasks.sort_values("start_time").groupby("task_name", as_index=False).last()
        last = last.sort_values("duration_sec")
        fig = go.Figure(go.Bar(
            x=last["duration_sec"], y=last["task_name"], orientation="h",
            marker_color=TEAL, text=[f"{v:.1f}" for v in last["duration_sec"]],
            textposition="outside",
            hovertemplate="%{y}<br>%{x:.1f} s<extra></extra>"))
        fig.update_layout(xaxis=dict(title="秒"), yaxis=dict(title=""))
        pad_xaxis(fig, last["duration_sec"])
        show(fig, 320)

with panel():
    section("运行环境实时状态", "宿主机资源监控（psutil 实时采样）")
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(str(ROOT.drive + "\\"))
    kpi_cards([
        {"label": "CPU 逻辑核", "value": psutil.cpu_count(logical=True), "hint": "单机运行"},
        {"label": "CPU 使用率", "value": f"{psutil.cpu_percent(interval=0.5):.1f}%",
         "hint": "采样 0.5 s"},
        {"label": "内存可用", "value": f"{mem.available / 1e9:.1f} GB",
         "hint": f"总量 {mem.total / 1e9:.1f} GB"},
        {"label": f"{ROOT.drive} 盘可用", "value": f"{disk.free / 1e9:.1f} GB",
         "hint": "项目所在磁盘"},
    ])

with panel():
    section("任务汇总", "按任务类型统计成功率与平均耗时")
    ts = data.task_summary()
    if guard(ts):
        ts_show = ts.copy()
        ts_show["last_run"] = dt_short(ts_show["last_run"])
        ts_show.columns = ["任务类型", "执行次数", "成功", "失败", "平均耗时(s)", "最近执行"]
        table(ts_show, height=250, column_config={
            "平均耗时(s)": st.column_config.NumberColumn("平均耗时(s)", format="%.2f"),
        })

note("说明：本机为单机 4 核 local 模式，PySpark 存在 JVM 启动与任务调度固定开销，"
     "数据规模较小时 Pandas 通常更快；规模增大后 Spark 的并行与列式读取优势才会显现。"
     "上表为真实测量值，未做任何放大或修饰；Spark 会话启动 5–8 s 未计入上表。", tone="warn")
footer()
