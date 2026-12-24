"""页面 1：数据管理（数据集注册、导入批次、原始文件信息、字段结构）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from dashboard import data
from dashboard.components import (
    dt_short, fmt_int, footer, guard, kpi_cards, note, page_header, panel, section, setup_page,
    table,
)

setup_page("数据管理", "🗂️")
page_header("数据管理",
            "数据集注册 · 导入批次 · 原始文件校验 · 字段结构。原始数据只读保存，"
            "任何清洗都不回写原始文件。",
            chips=["来源 NYC TLC 官方公开数据", "Parquet 原始格式"])

ds = data.datasets()
with panel():
    section("数据集注册", "记录数据来源、许可与说明，保证数据可追溯")
    if guard(ds, "尚未注册数据集，请先执行数据下载与 ODS 构建"):
        row = ds.iloc[0]
        registry = [
            {"属性": "数据集编号", "内容": row.get("dataset_id", "")},
            {"属性": "数据集名称", "内容": row.get("name", "")},
            {"属性": "来源地址", "内容": row.get("source_url", "")},
            {"属性": "许可说明", "内容": row.get("license_note", "")},
            {"属性": "数据集说明", "内容": row.get("description", "")},
        ]
        table(registry, column_config={
            "属性": st.column_config.Column("属性", width="small"),
            "内容": st.column_config.Column("内容", width="large"),
        })

with panel():
    section("导入批次", "每个原始文件一条批次记录；重复导入会留下多条记录，便于审计")
    batches = data.batches()
    if guard(batches):
        show_df = batches[["batch_id", "file_name", "data_month", "row_count", "size_bytes",
                           "status", "ingested_at"]].copy()
        show_df["size_bytes"] = (show_df["size_bytes"] / 1e6).round(1)
        show_df["ingested_at"] = dt_short(show_df["ingested_at"], "%m-%d %H:%M")
        show_df.columns = ["批次号", "文件名", "数据月份", "行数", "大小(MB)", "状态", "导入时间"]
        table(show_df, height=280, column_config={
            "行数": st.column_config.NumberColumn("行数", format="%d"),
            "大小(MB)": st.column_config.NumberColumn("大小(MB)", format="%.1f"),
        })
        # 同一文件重复导入会留下多条批次记录，汇总口径取每个文件最近一次的批次
        latest = show_df.sort_values("导入时间").groupby("文件名", as_index=False).last()
        kpi_cards([
            {"label": "原始文件数", "value": f"{latest['文件名'].nunique()} 个",
             "hint": f"含历史批次共 {len(show_df)} 次导入"},
            {"label": "累计导入行数", "value": fmt_int(latest["行数"].sum()),
             "hint": "按每文件最近批次汇总"},
            {"label": "累计数据量", "value": f"{latest['大小(MB)'].sum():.1f} MB",
             "hint": "Snappy 压缩前原始体积"},
        ], cols=3)
        st.caption("汇总口径：每个原始文件取最近一次导入批次，避免重复执行导致累计翻倍。")

with panel():
    section("原始文件校验", "下载后使用 pyarrow 元数据快速校验列结构与时间范围，不读全量数据")
    val = data.raw_validation()
    if val:
        kpi_cards([
            {"label": "文件数", "value": val.get("file_count", 0), "hint": "官方 Parquet 文件"},
            {"label": "总行数", "value": fmt_int(val.get("total_rows", 0)), "hint": "元数据统计"},
            {"label": "字段一致性", "value": "通过" if val.get("all_schema_ok") else "异常",
             "hint": "19 列原始 schema 全比对"},
            {"label": "覆盖月份", "value": f"{len(val.get('months', []))} 个月",
             "hint": ", ".join(val.get("months", []))},
        ])
        table([{"文件": f["file_name"], "行数": f["rows"], "行组": f["row_groups"],
                "大小(MB)": f["size_mb"], "列数": f["columns"],
                "字段一致": "是" if f["schema_ok"] else "否"}
               for f in val.get("files", [])], height=190)
        st.caption("时间范围未在元数据校验阶段统计（pickup_range 需扫描数据页），"
                   "实际时间范围由 ODS 建表后的分区字段保证。")
    else:
        guard(None, "尚未生成原始数据校验报告（reports/raw_validation.json）")

with panel():
    section("表结构查看", "选择 ODS / DWD 表查看真实 Parquet 字段与类型")
    inv = data.layer_inventory()
    tables = inv[inv["layer"].isin(["ODS", "DWD"])]["table"].tolist() if not inv.empty else []
    if tables:
        sel = st.selectbox("选择数据表", tables)
        schema = data.table_schema(sel)
        if guard(schema, "该表尚未落盘任何 Parquet 文件"):
            table(schema, height=320)
    else:
        guard(None, "尚未构建 ODS / DWD 层")

note("原始数据不做任何修改：<b>data/raw</b> 只读保存下载文件，ODS 层保留全部原始字段并附加 "
     "批次号、来源文件、来源 URL、导入时间等元数据。")
footer()
