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
    DANGER, dt_short, fmt_int, footer, guard, kpi_cards, note, pad_xaxis, page_header, panel,
    section, setup_page, show, table,
)

setup_page("ETL 任务管理", "⚙️")
page_header("ETL 任务管理",
            "任务执行记录 · 清洗规则命中分布 · 异常数据隔离。异常数据一律写入隔离区留档，不做物理删除。",
            chips=["R1–R9 清洗规则", "异常行保留可审计"])

report = data.etl_report()
if report:
    kpi_cards([
        {"label": "输入行数（ODS）", "value": fmt_int(report.get("input_rows")),
         "hint": "3 个月原始行程"},
        {"label": "输出行数（DWD）", "value": fmt_int(report.get("output_rows")),
         "hint": f"通过率 {report.get('pass_rate_pct')}%"},
        {"label": "异常隔离率", "value": f"{report.get('reject_rate_pct')}%",
         "hint": f"隔离 {fmt_int(report.get('rejected_rows'))} 行"},
        {"label": "重复剔除", "value": f"{fmt_int(report.get('duplicate_removed'))} 行",
         "hint": "全字段去重"},
    ])

with panel():
    section("ETL 任务执行记录", "task_log 记录每次任务的时间、输入输出量、状态与错误信息")
    tasks = data.tasks()
    if guard(tasks, "暂无任务记录，请先运行 ETL"):
        show_df = tasks[["task_name", "task_type", "layer", "start_time", "end_time",
                         "duration_sec", "input_rows", "output_rows", "rejected_rows", "status"]].copy()
        show_df["start_time"] = dt_short(show_df["start_time"], "%m-%d %H:%M")
        show_df["end_time"] = dt_short(show_df["end_time"], "%m-%d %H:%M")
        show_df.columns = ["任务名", "类型", "数据层", "开始", "结束", "耗时(s)",
                           "输入行", "输出行", "异常行", "状态"]
        table(show_df, height=330, column_config={
            "耗时(s)": st.column_config.NumberColumn("耗时(s)", format="%.1f"),
            "输入行": st.column_config.NumberColumn("输入行", format="%d"),
            "输出行": st.column_config.NumberColumn("输出行", format="%d"),
            "异常行": st.column_config.NumberColumn("异常行", format="%d"),
        })
        st.caption("按开始时间倒序；任务号（task_id）作为主键保留在 task_log 表中，页面不再展示以免撑宽表格。")

if report:
    reasons = report.get("reject_reasons", {})
    left, right = st.columns([3, 2], gap="medium")
    with left:
        with panel():
            section("异常原因分布", "每个异常行只记录首要原因；条内为计数，条外为少量原因的计数（占比见悬停）")
            if guard(None if not reasons else reasons, "尚未生成清洗报告"):
                labels = [v["label"] for v in reasons.values()]
                counts = [v["count"] for v in reasons.values()]
                shares = [c / max(report['input_rows'], 1) * 100 for c in counts]
                fig = go.Figure(go.Bar(
                    x=counts, y=labels, orientation="h", marker_color=DANGER,
                    customdata=shares,
                    text=[fmt_int(c) for c in counts],
                    textposition=["inside" if s >= 0.3 else "outside" for s in shares],
                    insidetextfont=dict(color="#FFFFFF"), insidetextanchor="end",
                    outsidetextfont=dict(color="#334155"),
                    hovertemplate="%{y}<br>%{x:,} 行 · 占输入 %{customdata:.2f}%<extra></extra>"))
                fig.update_layout(xaxis=dict(title="行数"), yaxis=dict(title=""),
                                  margin=dict(r=20))
                pad_xaxis(fig, counts, frac=1.16)
                show(fig, 330)
    with right:
        with panel():
            section("原始字段空值", "DWD 清洗前关键字段的空值统计")
            nulls = report.get("raw_null_counts", {})
            if guard(None if not nulls else nulls, "无空值统计"):
                df = st.dataframe(
                    [{"字段": k, "空值行数": v,
                      "空值率": f"{v / max(report['input_rows'], 1) * 100:.3f}%"}
                     for k, v in nulls.items()],
                    width="stretch", hide_index=True, height=330,
                    column_config={"空值行数": st.column_config.NumberColumn(format="%d")})
                st.caption("passenger_count 空值属 TLC 未采集，不计为“不合理”，"
                           "仅对 <0 或 >6 的取值判为异常。")

with panel():
    section("清洗规则清单", "阈值为可配置参数，集中定义在 config/settings.py")
    table(
        [{"规则编号": k, "规则含义": v} for k, v in
         [("REQUIRED_NULL", "必填字段为空"),
          ("INVALID_TIME_ORDER", "下车时间不晚于上车时间"),
          ("PICKUP_OUT_OF_MONTH", "上车时间不属于所属月份窗口"),
          ("DURATION_OUT_OF_RANGE", "时长 <0.5 分钟或 >1440 分钟"),
          ("DISTANCE_OUT_OF_RANGE", "距离 <0.1 英里或 >100 英里"),
          ("AMOUNT_OUT_OF_RANGE", "金额 <0 或 >1000 美元，或基础车费为负"),
          ("PASSENGER_OUT_OF_RANGE", "乘客数 >6 或 <0"),
          ("INVALID_LOCATION", "区域 ID 不在 1~265"),
          ("DUPLICATE", "全字段重复记录")]],
        height=372, column_config={
            "规则编号": st.column_config.Column("规则编号", width="medium"),
            "规则含义": st.column_config.Column("规则含义", width="large"),
        })

note("异常数据写入 <b>data/quarantine/yellow_taxi_rejects</b>（含 reject_reason），用于质量分析与规则调优，"
     "不做物理删除；DWD 只保留清洗通过的记录。数量守恒：ODS = DWD + 隔离 + 去重，差额 0。",
     tone="success")
footer()
