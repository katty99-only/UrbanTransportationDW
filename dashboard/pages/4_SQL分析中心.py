"""页面 4：SQL 分析中心（25 条业务查询的真实执行结果与 SQL 原文）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from dashboard import data
from dashboard.components import fmt_int, guard, hero, note, section, setup_page

setup_page("SQL 分析中心", "🔎")
hero("SQL 分析中心", "25 条真实执行的 Spark SQL 业务查询：明细层 18 条 + 汇总层 7 条，结果可逐条查看")

res = data.sql_results()
section("查询执行清单", "每条查询均通过 Spark SQL 在真实数据上执行，并导出 CSV 结果")
if guard(res, "尚未执行 SQL 分析，请运行 python scripts/run_sql.py"):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("查询总数", len(res))
    c2.metric("成功", int((res["status"] == "success").sum()))
    c3.metric("失败", int((res["status"] != "success").sum()))
    c4.metric("总耗时(s)", f"{res['duration_sec'].sum():.1f}")

    show = res[["query_id", "query_name", "layer", "row_count", "duration_sec",
                "status", "executed_at"]].copy()
    show.columns = ["编号", "查询名称", "数据层", "结果行数", "耗时(s)", "状态", "执行时间"]
    st.dataframe(show, use_container_width=True, hide_index=True, height=300)

section("查询详情", "选择编号查看 SQL 原文与执行结果")
ids = res["query_id"].tolist()
qid = st.selectbox("查询编号", ids)
row = res[res["query_id"] == qid].iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("结果行数", fmt_int(row["row_count"]))
c2.metric("执行耗时", f"{row['duration_sec']:.2f}s")
c3.metric("数据层", row["layer"])
c4.metric("状态", row["status"])

with st.expander("查看 SQL 原文", expanded=True):
    st.code(data.sql_file_text(qid), language="sql")

result = data.sql_result_csv(qid)
if result.empty:
    st.info("该查询返回 0 行（例如同比分析在仅 3 个月数据覆盖下无匹配年份），"
            "或结果文件不存在。")
else:
    st.dataframe(result, use_container_width=True, hide_index=True, height=380)
    st.download_button("下载 CSV 结果", result.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"{qid}_result.csv", mime="text/csv")

note("SQL 文件按数据层归档：sql/dwd（明细层查询）、sql/dws（汇总层查询）、"
     "sql/ads（应用层构建 SQL）。执行器 scripts/run_sql.py 会自动注册临时视图并留痕到 task_log。")
