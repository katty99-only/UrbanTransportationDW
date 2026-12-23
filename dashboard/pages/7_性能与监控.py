"""页面 7：性能与监控（Pandas vs PySpark 实测对比、任务耗时、运行环境）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plotly.graph_objects as go
import psutil
import streamlit as st

from dashboard import data
from dashboard.components import PLOTLY_CONFIG, fmt_int, guard, hero, note, section, setup_page, style_fig

setup_page("性能与监控", "📈")
hero("性能与监控", "同一聚合任务在 Pandas 与 PySpark 上的实测耗时、内存峰值与任务执行时长")

perf = data.performance()
section("性能基准结果", "同一业务聚合（按小时统计行程量与营收）在两种引擎上的真实测量")
if guard(perf, "尚未运行性能基准，请执行 python scripts/run_performance.py"):
    show = perf[["engine", "scenario", "scale_rows", "duration_sec", "peak_memory_mb",
                 "repeat_idx", "measured_at"]].copy()
    # 元数据库里存的是字节，展示时换算成 MB
    show["peak_memory_mb"] = (show["peak_memory_mb"] / 2 ** 20).round(0)
    show.columns = ["引擎", "测试场景", "数据规模(行)", "耗时(s)", "内存峰值(MB)",
                    "第几次", "测量时间"]
    st.dataframe(show, use_container_width=True, hide_index=True, height=300)

    summary = perf.groupby(["engine", "scale_rows"], as_index=False).agg(
        duration=("duration_sec", "mean"), memory=("peak_memory_mb", "max"))
    fig = go.Figure()
    for engine, color in (("pandas", "#F59E0B"), ("pyspark", "#1F6FEB")):
        sub = summary[summary["engine"] == engine]
        if len(sub):
            fig.add_trace(go.Bar(x=sub["scale_rows"], y=sub["duration"], name=engine,
                                 marker_color=color,
                                 text=sub["duration"].round(1), textposition="outside"))
    fig.update_layout(barmode="group", xaxis=dict(title="数据规模（行）", type="category"),
                      yaxis=dict(title="平均耗时（秒）"), height=340,
                      margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)

    piv = summary.pivot(index="scale_rows", columns="engine", values="duration")
    if {"pandas", "pyspark"} <= set(piv.columns):
        piv["pyspark/pandas"] = (piv["pyspark"] / piv["pandas"]).round(2)
        st.dataframe(piv.reset_index(), use_container_width=True, hide_index=True)
    note("说明：本机为单机 4 核 local 模式，PySpark 存在 JVM 启动与任务调度固定开销。"
         "数据规模较小时 Pandas 通常更快；规模增大后 Spark 的并行与磁盘列式读取优势才会显现。"
         "上表为真实测量值，未做任何放大或修饰。")

section("任务执行耗时", "各数据层构建任务的最近一次耗时")
tasks = data.tasks()
if guard(tasks):
    last = (tasks.sort_values("start_time").groupby("task_name", as_index=False).last())
    last = last.sort_values("duration_sec")
    fig = go.Figure(go.Bar(x=last["duration_sec"], y=last["task_name"], orientation="h",
                           marker_color="#0EA5A4",
                           text=last["duration_sec"].round(1), textposition="outside"))
    fig.update_layout(xaxis=dict(title="秒"), yaxis=dict(title=""), height=300,
                      margin=dict(l=10, r=30, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)

section("运行环境实时状态", "宿主机资源监控（psutil 实时采样）")
c1, c2, c3, c4 = st.columns(4)
mem = psutil.virtual_memory()
disk = psutil.disk_usage(str(ROOT.drive + "\\"))
c1.metric("CPU 逻辑核", psutil.cpu_count(logical=True))
c2.metric("CPU 使用率", f"{psutil.cpu_percent(interval=0.5):.1f}%")
c3.metric("内存可用", f"{mem.available / 1e9:.1f} GB")
c4.metric(f"{ROOT.drive} 盘可用", f"{disk.free / 1e9:.1f} GB")

section("任务汇总", "按任务类型统计成功率与平均耗时")
st.dataframe(data.task_summary(), use_container_width=True, hide_index=True)
