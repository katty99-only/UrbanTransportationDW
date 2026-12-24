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
    ACCENT, MUTED, fmt_int, footer, guard, kpi_cards, note, pad_xaxis, page_header, panel,
    pipeline_flow, section, setup_page, show, table,
)

setup_page("数据仓库管理", "🏛️")
page_header("数据仓库管理",
            "ODS 原始层 → DWD 明细层 → DWS 汇总层 → ADS 应用层。Parquet 列式存储 + 按月分区，"
            "每层职责单一、可回溯、可重跑。",
            chips=["4 层仓库", "DWD / ODS 按月分区", "236 字段数据字典"])

inv = data.layer_inventory()

if not guard(inv, "尚未构建数据仓库，请先运行 scripts/run_pipeline.py"):
    footer()
    st.stop()

agg = inv.groupby("layer", as_index=False).agg(
    rows=("rows", "sum"), size_mb=("size_mb", "sum"), tables=("table", "count"),
    files=("files", "sum"))
# 固定业务顺序：ODS → DWD → DWS → ADS → 隔离区
layer_order = ["ODS", "DWD", "DWS", "ADS", "隔离区"]
agg["order"] = agg["layer"].apply(lambda x: layer_order.index(x) if x in layer_order else 99)
agg = agg.sort_values("order").drop(columns="order").reset_index(drop=True)

kpi_cards([
    {"label": "仓库层数", "value": "4 层 + 隔离区",
     "hint": "ODS / DWD / DWS / ADS"},
    {"label": "明细层行数", "value": fmt_int(inv[inv["layer"] == "DWD"]["rows"].sum()),
     "hint": "DWD 清洗后可用明细"},
    {"label": "表数量", "value": f"{int(agg['tables'].sum())} 张",
     "hint": "Parquet 数据集目录"},
    {"label": "存储占用", "value": f"{agg['size_mb'].sum():,.0f} MB",
     "hint": "Snappy 压缩后体积"},
])

LAYER_META = {
    "ODS": ("l-ods", "ODS 原始层", "原始 19 字段 + 批次/来源元数据"),
    "DWD": ("l-dwd", "DWD 明细层", "清洗 + 派生，37 字段"),
    "DWS": ("l-dws", "DWS 汇总层", "7 张主题汇总表"),
    "ADS": ("l-ads", "ADS 应用层", "12 张看板直取指标表"),
    "隔离区": ("l-quarantine", "隔离区", "异常行程留档，可审计"),
}

with panel():
    section("分层概览", "行数来自 Parquet 元数据统计，不触发表扫描")
    cols = st.columns(len(agg), gap="small")
    for col, (_, row) in zip(cols, agg.iterrows()):
        cls, name, desc = LAYER_META.get(row["layer"], ("l-ods", row["layer"], ""))
        size = float(row["size_mb"])
        size_text = f"{size:,.1f} MB" if size >= 0.1 else f"{size * 1024:,.0f} KB"
        with col:
            st.markdown(
                f'<div class="utdw-layer {cls}">'
                f'<div class="utdw-layer__name"><span>{name}</span>'
                f'<span style="font-weight:500;color:{MUTED};font-size:.74rem">'
                f'{int(row["tables"])} 表</span></div>'
                f'<div class="utdw-layer__rows">{fmt_int(row["rows"])}</div>'
                f'<div class="utdw-layer__meta">{desc}<br>{int(row["files"])} 个文件 · '
                f'{size_text}</div></div>',
                unsafe_allow_html=True)

    st.write("")
    show_df = inv.copy()
    show_df.columns = ["数据层", "表名", "文件数", "行数", "大小(MB)", "分区数", "分区键示例"]
    show_df = show_df.drop(columns=["分区键示例"])
    table(show_df, height=372, column_config={
        "行数": st.column_config.NumberColumn("行数", format="%d"),
        "大小(MB)": st.column_config.NumberColumn("大小(MB)", format="%.3f"),
    })
    st.caption("分区键统一为 data_month（分区数 3），DWS / ADS 为单文件聚合表，不做分区。")

with panel():
    section("数据血缘关系", "源文件 → ODS → DWD → DWS → ADS → 指标服务 → 看板，节点数值为真实行数与文件量")
    li = agg.set_index("layer")
    pipeline_flow([
        {"tag": "源文件 TLC", "value": f"{int(li.loc['ODS', 'files'])} 个 Parquet",
         "meta": f"{fmt_int(int(li.loc['ODS', 'rows']))} 行 · {li.loc['ODS', 'size_mb']:,.0f} MB",
         "color": "#94A3B8"},
        {"tag": "ODS 原始层", "value": fmt_int(int(li.loc["ODS", "rows"])),
         "meta": f"{int(li.loc['ODS', 'tables'])} 表 · 19 字段 + 批次元数据", "color": ACCENT},
        {"tag": "DWD 明细层", "value": fmt_int(int(li.loc["DWD", "rows"])),
         "meta": f"{int(li.loc['DWD', 'tables'])} 表 · 清洗后 37 字段", "color": "#0E9F9F"},
        {"tag": "DWS 汇总层", "value": f"{fmt_int(int(li.loc['DWS', 'rows']))} 行",
         "meta": f"{int(li.loc['DWS', 'tables'])} 张主题汇总表", "color": "#D97706"},
        {"tag": "ADS 应用层", "value": f"{fmt_int(int(li.loc['ADS', 'rows']))} 行",
         "meta": f"{int(li.loc['ADS', 'tables'])} 张看板直取指标表", "color": "#7C3AED"},
        {"tag": "服务与看板", "value": "SQLite → Streamlit",
         "meta": "指标服务只读 · 9 页看板", "color": "#0E9F6E"},
    ])
    st.caption("血缘链路按实际构建依赖绘制：DWS 从 DWD 聚合，ADS 从 DWS/DWD 取数并写入指标服务表，"
               "看板只读取服务表，不回写仓库。")

with panel():
    section("各层存储占用", "单位 MB，隔离区与四层仓库并列展示；DWS / ADS 为聚合小表，体积不足 0.1 MB")
    colors = {"ODS": "#2563EB", "DWD": "#0E9F9F", "DWS": "#D97706", "ADS": "#7C3AED",
              "隔离区": "#DC2626"}
    sizes = [float(v) for v in agg["size_mb"]]
    labels = [f"{v:,.1f} MB" if v >= 0.1 else f"{v * 1024:,.0f} KB" for v in sizes]
    fig = go.Figure(go.Bar(
        x=sizes, y=agg["layer"], orientation="h",
        marker_color=[colors.get(l, ACCENT) for l in agg["layer"]],
        text=labels, textposition="outside",
        hovertemplate="%{y}<br>%{x:,.3f} MB<extra></extra>"))
    pad_xaxis(fig, sizes, frac=1.3)
    fig.update_layout(xaxis=dict(title="MB"), yaxis=dict(title="", autorange="reversed"))
    show(fig, 260)

with panel():
    section("表结构浏览", "选择任意一层的数据表查看真实 Parquet schema")
    table_options = inv["table"].tolist()
    sel = st.selectbox("数据表", table_options)
    schema = data.table_schema(sel)
    if guard(schema, "该表尚未落盘任何 Parquet 文件"):
        table(schema, height=360)

with st.expander("查看完整数据字典（docs/data_dictionary.md）", expanded=False):
    md = data.data_dictionary_md()
    st.markdown(md if md else "尚未生成数据字典文档。")

note("分区分层原则：DWD 与 ODS 按 <b>data_month</b> 分区（3 个分区，避免小文件与过度分区）；"
     "DWS / ADS 为聚合结果，单文件存储，便于看板快速读取。")
footer()
