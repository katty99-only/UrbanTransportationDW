"""页面 2：ETL 任务管理（执行记录、清洗规则效果、异常隔离分析）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plotly.graph_objects as go
import streamlit as st

from dashboard import data
from dashboard.components import (
    PLOTLY_CONFIG, fmt_int, guard, hero, note, section, setup_page, style_fig,
)

setup_page("ETL 任务管理", "⚙️")
hero("ETL 任务管理", "任务执行记录 · 清洗规则命中分布 · 异常数据隔离（异常不删除，全部留档）")

tasks = data.tasks()
section("ETL 任务执行记录", "task_log 记录每次任务的时间、输入输出量、状态与错误信息")
if guard(tasks, "暂无任务记录，请先运行 ETL"):
    show = tasks[["task_id", "task_name", "task_type", "layer", "start_time", "end_time",
                  "duration_sec", "input_rows", "output_rows", "rejected_rows", "status"]]
    show.columns = ["任务号", "任务名", "类型", "数据层", "开始", "结束", "耗时(s)",
                    "输入行", "输出行", "异常行", "状态"]
    st.dataframe(show, use_container_width=True, hide_index=True, height=320)

report = data.etl_report()
if report:
    section("清洗结果总览", "规则命中 → 异常隔离 → 去重 → 派生字段，全流程可审计")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("输入行数", fmt_int(report.get("input_rows")))
    c2.metric("输出行数（DWD）", fmt_int(report.get("output_rows")))
    c3.metric("异常隔离率", f"{report.get('reject_rate_pct')}%")
    c4.metric("重复剔除行数", fmt_int(report.get("duplicate_removed")))

    reasons = report.get("reject_reasons", {})
    left, right = st.columns([3, 2])
    with left:
        section("异常原因分布", "每个异常行只记录首要原因，计数之和等于异常总量")
        if reasons:
            labels = [v["label"] for v in reasons.values()]
            counts = [v["count"] for v in reasons.values()]
            fig = go.Figure(go.Bar(x=counts, y=labels, orientation="h",
                                   marker_color="#EF4444",
                                   text=[fmt_int(c) for c in counts],
                                   textposition="outside"))
            fig.update_layout(xaxis=dict(title="行数"), yaxis=dict(title=""))
            st.plotly_chart(style_fig(fig, 330), use_container_width=True, config=PLOTLY_CONFIG)
    with right:
        section("原始字段空值", "DWD 清洗前的关键字段空值统计")
        nulls = report.get("raw_null_counts", {})
        if nulls:
            st.dataframe(
                [{"字段": k, "空值行数": v,
                  "空值率": f"{v / max(report['input_rows'], 1) * 100:.3f}%"}
                 for k, v in nulls.items()],
                use_container_width=True, hide_index=True)

    section("清洗规则清单", "阈值为可配置参数，集中定义在 config/settings.py")
    st.dataframe(
        [{"规则编号": k, "规则含义": v} for k, v in
         [("REQUIRED_NULL", "必填字段为空"),
          ("INVALID_TIME_ORDER", "下车时间不晚于上车时间"),
          ("PICKUP_OUT_OF_MONTH", "上车时间超出所属月份窗口（±1 天）"),
          ("DURATION_OUT_OF_RANGE", "时长 <0.5 分钟或 >1440 分钟"),
          ("DISTANCE_OUT_OF_RANGE", "距离 <0.1 英里或 >100 英里"),
          ("AMOUNT_OUT_OF_RANGE", "金额 <0 或 >1000 美元，或基础车费为负"),
          ("PASSENGER_OUT_OF_RANGE", "乘客数 >6 或为空"),
          ("INVALID_LOCATION", "区域 ID 不在 1~265")]],
        use_container_width=True, hide_index=True)

note("异常数据写入 data/quarantine/yellow_taxi_rejects（含 reject_reason），"
     "用于质量分析与规则调优，不做物理删除；DWD 只保留清洗通过的记录。")
