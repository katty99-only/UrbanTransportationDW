"""页面 6：数据质量看板（8 类检查结果、历史趋势、异常结构）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plotly.graph_objects as go
import streamlit as st

from dashboard import data
from dashboard.components import PLOTLY_CONFIG, fmt_int, guard, hero, note, section, setup_page, style_fig

setup_page("数据质量", "🛡️")
hero("数据质量", "字段完整性 · 类型正确性 · 业务唯一性 · 重复率 · 时间范围 · 数值合理性 · 分层一致性 · 数量守恒")

qc = data.quality_results()
if not guard(qc, "尚未生成质量报告，请运行 python scripts/run_quality.py"):
    st.stop()

run_id = qc["run_id"].iloc[0]
total = len(qc)
passed = int((qc["status"] == "pass").sum())
failed = total - passed
c1, c2, c3, c4 = st.columns(4)
c1.metric("检查项", total)
c2.metric("通过", passed)
c3.metric("失败", failed)
c4.metric("通过率", f"{passed / total * 100:.1f}%")
st.caption(f"质量检查运行编号：{run_id}　·　检查时间：{qc['checked_at'].max()}")

section("检查明细", "状态为失败的项会在下方单独列出，便于修复追踪")
show = qc[["layer", "table_name", "check_name", "metric_value", "threshold", "status", "detail"]].copy()
show.columns = ["数据层", "数据表", "检查项", "实测值", "阈值", "状态", "说明"]
st.dataframe(show, use_container_width=True, hide_index=True, height=420)

if failed:
    section("未通过项", "需要复检或修复的数据质量问题")
    bad = qc[qc["status"] != "pass"]
    for _, r in bad.iterrows():
        st.error(f"[{r['layer']}] {r['table_name']} · {r['check_name']}："
                 f"实测 {r['metric_value']}，阈值 {r['threshold']}　{r['detail']}")

left, right = st.columns(2)
with left:
    section("各层检查通过率", "按数据层统计")
    grp = qc.groupby("layer", as_index=False).agg(
        total=("status", "size"),
        passed=("status", lambda s: int((s == "pass").sum())))
    grp["rate"] = grp["passed"] / grp["total"] * 100
    fig = go.Figure(go.Bar(x=grp["layer"], y=grp["rate"], text=grp["rate"].round(1),
                           marker_color="#0EA5A4"))
    fig.update_layout(yaxis=dict(title="通过率 %"), xaxis=dict(title=""),
                      height=280, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)

with right:
    section("异常数据结构", "隔离区各异常原因占比（来自 ETL 清洗报告）")
    report = data.etl_report()
    reasons = report.get("reject_reasons", {})
    if reasons:
        fig = go.Figure(go.Pie(labels=[v["label"] for v in reasons.values()],
                               values=[v["count"] for v in reasons.values()], hole=0.5))
        fig.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10),
                          font=dict(family="Microsoft YaHei", size=11))
        st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)

section("历史运行记录", "每次质量检查都会留存运行编号")
runs = data.quality_runs()
st.dataframe(runs, use_container_width=True, hide_index=True)

note("质量阈值集中维护在 config/settings.py；检查逻辑见 monitoring/quality.py，"
     "结果同时写入 metadata/quality_results 表与 reports/quality/ 目录。")

