"""页面 3：数据仓库管理（四层结构、数据量、血缘关系、数据字典）。"""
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

setup_page("数据仓库管理", "🏛️")
hero("数据仓库管理", "ODS 原始层 → DWD 明细层 → DWS 汇总层 → ADS 应用层，Parquet 列式存储 + 按月分区")

inv = data.layer_inventory()
section("分层数据量", "行数来自 Parquet 元数据统计，不触发表扫描")
if guard(inv, "尚未构建数据仓库"):
    show = inv.copy()
    show.columns = ["数据层", "表名", "文件数", "行数", "大小(MB)", "分区数", "分区键示例"]
    st.dataframe(show, use_container_width=True, hide_index=True)

    agg = inv.groupby("layer", as_index=False).agg(rows=("rows", "sum"),
                                                   size_mb=("size_mb", "sum"),
                                                   tables=("table", "count"))
    fig = go.Figure(go.Bar(x=agg["layer"], y=agg["size_mb"], text=agg["size_mb"],
                           marker_color=["#1F6FEB", "#0EA5A4", "#F59E0B", "#7C3AED", "#EF4444"]))
    fig.update_layout(yaxis=dict(title="存储大小 (MB)"), xaxis=dict(title=""))
    st.plotly_chart(style_fig(fig, 300, "各层存储占用"), use_container_width=True,
                    config=PLOTLY_CONFIG)

section("数据血缘关系", "源文件 → ODS → DWD → DWS → ADS → 服务层")
fig = go.Figure(go.Sankey(
    node=dict(
        label=["TLC 原始 Parquet", "taxi_zone_lookup", "ODS 原始层", "DWD 明细层",
               "DWS 7 张汇总表", "ADS 12 张应用表", "SQLite 指标服务", "Streamlit 看板"],
        color=["#93C5FD", "#93C5FD", "#1F6FEB", "#0EA5A4", "#F59E0B", "#7C3AED",
               "#10B981", "#EF4444"],
        pad=18, thickness=18,
    ),
    link=dict(
        source=[0, 1, 2, 3, 4, 3, 5, 6],
        target=[2, 2, 3, 4, 5, 5, 6, 7],
        value=[3, 1, 3, 7, 12, 2, 12, 12],
        color=["rgba(31,111,235,.25)"] * 8,
    ),
))
fig.update_layout(height=330, margin=dict(l=10, r=10, t=10, b=10),
                  font=dict(family="Microsoft YaHei", size=12))
st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)

section("表结构浏览", "选择任意一层的数据表查看真实 Parquet schema")
table_options = inv["table"].tolist() if not inv.empty else []
if table_options:
    sel = st.selectbox("数据表", table_options)
    st.dataframe(data.table_schema(sel), use_container_width=True, hide_index=True, height=380)

with st.expander("查看完整数据字典（docs/data_dictionary.md）", expanded=False):
    md = data.data_dictionary_md()
    st.markdown(md if md else "尚未生成数据字典文档。")

note("分区分层原则：DWD 与 ODS 按 data_month 分区（3 个分区，避免小文件与过度分区）；"
     "DWS/ADS 为聚合结果，单文件存储，便于看板快速读取。")
