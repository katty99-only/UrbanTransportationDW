"""页面 1：数据管理（数据集注册、导入批次、原始文件信息、字段结构）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from dashboard import data
from dashboard.components import fmt_int, guard, hero, note, section, setup_page

setup_page("数据管理", "🗂️")
hero("数据管理", "数据集注册 · 导入批次 · 文件校验 · 字段结构（数据源：NYC TLC 官方公开数据）")

ds = data.datasets()
section("数据集注册", "记录数据来源、许可与说明，保证数据可追溯")
if guard(ds, "尚未注册数据集，请先执行数据下载与 ODS 构建"):
    st.dataframe(ds, use_container_width=True, hide_index=True)

section("导入批次", "每个原始文件一条批次记录，可重复执行导入")
batches = data.batches()
if guard(batches):
    show = batches[["batch_id", "file_name", "data_month", "row_count", "size_bytes",
                    "status", "ingested_at"]].copy()
    show["size_bytes"] = (show["size_bytes"] / 1e6).round(1)
    show.columns = ["批次号", "文件名", "数据月份", "行数", "大小(MB)", "状态", "导入时间"]
    st.dataframe(show, use_container_width=True, hide_index=True)
    # 同一文件重复导入会留下多条批次记录，汇总口径取每个文件最近一次的批次
    latest = show.sort_values("导入时间").groupby("文件名", as_index=False).last()
    c1, c2, c3 = st.columns(3)
    c1.metric("原始文件数", f"{latest['文件名'].nunique()} 个", help=f"含历史批次共 {len(show)} 次导入记录")
    c2.metric("累计导入行数", fmt_int(latest["行数"].sum()))
    c3.metric("累计数据量(MB)", f"{latest['大小(MB)'].sum():.1f}")
    st.caption("汇总口径：每个原始文件取最近一次导入批次，避免重复执行导致累计翻倍。")

section("原始文件校验", "下载后使用 pyarrow 元数据快速校验列结构与时间范围")
val = data.raw_validation()
if val:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("文件数", val.get("file_count", 0))
    c2.metric("总行数", fmt_int(val.get("total_rows", 0)))
    c3.metric("字段一致性", "通过" if val.get("all_schema_ok") else "异常")
    c4.metric("覆盖月份", len(val.get("months", [])))
    st.dataframe(
        [{"文件": f["file_name"], "行数": f["rows"], "行组": f["row_groups"],
          "大小(MB)": f["size_mb"], "列数": f["columns"],
          "字段一致": "是" if f["schema_ok"] else "否",
          "最小上车时间": (f.get("pickup_range") or {}).get("min", ""),
          "最大上车时间": (f.get("pickup_range") or {}).get("max", "")}
         for f in val.get("files", [])],
        use_container_width=True, hide_index=True,
    )
else:
    note("尚未生成原始数据校验报告（reports/raw_validation.json）。")

section("表结构查看", "选择 ODS/DWD 表即可查看真实 Parquet 字段与类型")
inv = data.layer_inventory()
tables = inv[inv["layer"].isin(["ODS", "DWD"])]["table"].tolist() if not inv.empty else []
sel = st.selectbox("选择数据表", tables if tables else ["暂无表"])
if tables:
    schema = data.table_schema(sel)
    st.dataframe(schema, use_container_width=True, hide_index=True, height=320)

note("原始数据不做任何修改：data/raw 只读保存下载文件，ODS 层保留全部原始字段并附加 "
     "批次号、来源文件、来源 URL、导入时间等元数据。")
