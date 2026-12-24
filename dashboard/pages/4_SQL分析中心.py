"""页面 4：SQL 分析中心（25 条业务查询的真实执行结果与 SQL 原文）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from dashboard import data
from dashboard.components import (
    dt_short, empty_state, fmt_int, footer, guard, kpi_cards, note, page_header, panel, section,
    setup_page, table,
)

setup_page("SQL 分析中心", "🔎")
page_header("SQL 分析中心",
            "25 条真实执行的 Spark SQL 业务查询：明细层 18 条 + 汇总层 7 条，"
            "每条都在 918 万行明细上跑过，结果可逐条查看与下载。",
            chips=["25 / 25 执行成功", "Spark SQL on Parquet"])

res = data.sql_results()
if not guard(res, "尚未执行 SQL 分析，请运行 python scripts/run_sql.py"):
    footer()
    st.stop()

success = int((res["status"] == "success").sum())
failed = int((res["status"] != "success").sum())
kpi_cards([
    {"label": "查询总数", "value": f"{len(res)} 条", "hint": "明细层 + 汇总层"},
    {"label": "执行成功", "value": f"{success} 条", "hint": "结果 CSV 已落盘"},
    {"label": "执行失败", "value": f"{failed} 条",
     "hint": "失败会记录错误信息与 SQL" if failed else "无失败查询"},
    {"label": "累计耗时", "value": f"{res['duration_sec'].sum():.1f} s",
     "hint": f"单条均值 {res['duration_sec'].mean():.2f} s"},
])

with panel():
    section("查询执行清单", "每条查询均通过 Spark SQL 在真实数据上执行，并导出 CSV 结果")
    layers = ["全部"] + sorted(res["layer"].unique().tolist())
    head, filt = st.columns([3, 1])
    with head:
        st.caption("按执行层筛选，便于对照数仓分层职责。")
    with filt:
        layer_sel = st.selectbox("数据层", layers, label_visibility="collapsed")
    view = res if layer_sel == "全部" else res[res["layer"] == layer_sel]
    show_df = view[["query_id", "query_name", "layer", "row_count", "duration_sec",
                    "status", "executed_at"]].copy()
    show_df["status"] = show_df["status"].map(lambda s: "成功" if s == "success" else "失败")
    show_df["executed_at"] = dt_short(show_df["executed_at"], "%m-%d %H:%M")
    show_df.columns = ["编号", "查询名称", "数据层", "结果行数", "耗时(s)", "状态", "执行时间"]
    table(show_df, height=340, column_config={
        "编号": st.column_config.Column("编号", width="small"),
        "结果行数": st.column_config.NumberColumn("结果行数", format="%d"),
        "耗时(s)": st.column_config.NumberColumn("耗时(s)", format="%.2f"),
    })

with panel():
    section("查询详情", "左侧查看执行指标与结果表，展开可看完整 SQL 原文")
    ids = res["query_id"].tolist()
    qid = st.selectbox("查询编号", ids,
                       format_func=lambda q: f"{q} · {res[res['query_id'] == q].iloc[0]['query_name']}")
    row = res[res["query_id"] == qid].iloc[0]
    kpi_cards([
        {"label": "结果行数", "value": fmt_int(row["row_count"]), "hint": "本次执行返回"},
        {"label": "执行耗时", "value": f"{row['duration_sec']:.2f} s", "hint": "Spark SQL"},
        {"label": "数据层", "value": str(row["layer"]), "hint": "查询所依赖的仓库层"},
        {"label": "状态", "value": "成功" if row["status"] == "success" else "失败",
         "hint": f"执行于 {str(row['executed_at'])[:16]}"},
    ])

    result = data.sql_result_csv(qid)
    if result.empty:
        empty_state("该查询返回 0 行",
                    "例如同比分析在仅 3 个月数据覆盖下没有上年同月样本；也可能结果文件未生成。",
                    icon="🗒️")
    else:
        table(result, height=340)
        st.caption("结果表列较多时可横向滚动查看；下载按钮导出完整 CSV。")
        st.download_button("下载 CSV 结果", result.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"{qid}_result.csv", mime="text/csv")

    with st.expander("查看 SQL 原文", expanded=False):
        st.code(data.sql_file_text(qid) or "-- 未找到对应 SQL 文件", language="sql")

note("SQL 文件按数据层归档：<b>sql/dwd</b>（明细层查询）、<b>sql/dws</b>（汇总层查询）、"
     "<b>sql/ads</b>（应用层构建 SQL）。执行器 scripts/run_sql.py 会自动注册临时视图并留痕到 task_log。")
footer()
