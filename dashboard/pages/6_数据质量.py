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
from dashboard.components import (
    SUCCESS, dt_short, fmt_int, footer, guard, kpi_cards, note, pad_xaxis, page_header,
    panel, section, setup_page, show, table,
)

setup_page("数据质量", "🛡️")
page_header("数据质量",
            "字段完整性 · 类型正确性 · 业务唯一性 · 重复率 · 时间范围 · 数值合理性 · 分层一致性 · 数量守恒，"
            "共 22 项自动检查。",
            chips=["8 类检查", "每次运行留档可对比"])

qc = data.quality_results()
if not guard(qc, "尚未生成质量报告，请运行 python scripts/run_quality.py"):
    footer()
    st.stop()

run_id = qc["run_id"].iloc[0]
total = len(qc)
passed = int((qc["status"] == "pass").sum())
failed = total - passed
checked_at = str(qc["checked_at"].max())[:16]

kpi_cards([
    {"label": "检查项", "value": f"{total} 项", "hint": "覆盖 4 层 + 隔离区"},
    {"label": "通过", "value": f"{passed} 项", "hint": "阈值内即通过"},
    {"label": "失败", "value": f"{failed} 项", "hint": "失败项下方单独列出" if failed else "无失败项"},
    {"label": "通过率", "value": f"{passed / total * 100:.1f}%", "hint": f"运行编号 {run_id}"},
])
st.caption(f"质量检查运行编号：{run_id}　·　检查时间：{checked_at}")

with panel():
    section("检查明细", "按数据层与检查项排列；失败项会在页面下方单独提示")
    show_df = qc[["layer", "table_name", "check_name", "metric_value", "threshold",
                  "status", "detail"]].copy()
    show_df["status"] = show_df["status"].map(lambda s: "通过" if s == "pass" else "未通过")
    show_df.columns = ["数据层", "数据表", "检查项", "实测值", "阈值", "状态", "说明"]
    table(show_df, height=380)

if failed:
    section("未通过项", "需要复检或修复的数据质量问题")
    for _, r in qc[qc["status"] != "pass"].iterrows():
        st.error(f"[{r['layer']}] {r['table_name']} · {r['check_name']}："
                 f"实测 {r['metric_value']}，阈值 {r['threshold']}　{r['detail']}")

left, right = st.columns(2, gap="medium")
with left:
    with panel():
        section("各层检查通过率", "按数据层统计，全部为 100% 时说明分层口径一致")
        grp = qc.groupby("layer", as_index=False).agg(
            total=("status", "size"),
            passed=("status", lambda s: int((s == "pass").sum())))
        grp["rate"] = grp["passed"] / grp["total"] * 100
        fig = go.Figure(go.Bar(
            x=grp["layer"], y=grp["rate"],
            marker_color=[SUCCESS if v >= 100 else "#D97706" for v in grp["rate"]],
            text=[f"{int(p)}/{int(t)}" for p, t in zip(grp["passed"], grp["total"])],
            textposition="outside",
            customdata=grp["rate"],
            hovertemplate="%{x}<br>通过 %{text} 项 · 通过率 %{customdata:.1f}%<extra></extra>"))
        fig.update_layout(yaxis=dict(title="通过率 %", range=[0, 118]), xaxis=dict(title=""))
        show(fig, 300)

with right:
    with panel():
        section("异常数据结构", "隔离区各异常原因的行数分布（来源 ETL 清洗报告，占比见悬停）")
        report = data.etl_report()
        reasons = report.get("reject_reasons", {})
        if guard(None if not reasons else reasons, "尚未生成清洗报告"):
            labels = [v["label"] for v in reasons.values()]
            counts = [v["count"] for v in reasons.values()]
            shares = [c / max(report['input_rows'], 1) * 100 for c in counts]
            fig = go.Figure(go.Bar(
                x=counts, y=labels, orientation="h",
                marker=dict(color=counts, colorscale="Reds", showscale=False),
                customdata=shares,
                text=[fmt_int(c) for c in counts],
                textposition=["inside" if s >= 0.3 else "outside" for s in shares],
                insidetextfont=dict(color="#FFFFFF", size=10.5), insidetextanchor="end",
                outsidetextfont=dict(color="#334155", size=10.5),
                hovertemplate="%{y}<br>%{x:,} 行 · 占输入 %{customdata:.2f}%<extra></extra>"))
            fig.update_layout(xaxis=dict(title="行数"), yaxis=dict(title=""), margin=dict(r=20))
            pad_xaxis(fig, counts, frac=1.16)
            show(fig, 300)

with panel():
    section("历史运行记录", "每次质量检查都会留存运行编号，便于追溯数据变化")
    runs = data.quality_runs()
    if guard(runs):
        runs_show = runs.copy()
        runs_show["checked_at"] = dt_short(runs_show["checked_at"], "%m-%d %H:%M")
        runs_show.columns = ["运行编号", "检查时间", "检查项", "通过数"]
        table(runs_show, height=200, column_config={
            "检查项": st.column_config.NumberColumn("检查项", format="%d"),
            "通过数": st.column_config.NumberColumn("通过数", format="%d"),
        })

note("质量阈值集中维护在 <b>config/settings.py</b>；检查逻辑见 monitoring/quality.py，"
     "结果同时写入 metadata/quality_results 表与 reports/quality/ 目录。")
footer()
