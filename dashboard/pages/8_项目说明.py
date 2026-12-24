"""页面 8：项目说明（架构、技术栈、数据来源、运行方式与限制）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from dashboard.components import footer, kpi_cards, note, page_header, panel, section, setup_page, table

setup_page("项目说明", "📘")
page_header("项目说明",
            "《基于 Apache Spark 的城市交通大数据仓库设计与智能分析平台》——"
            "真实公开数据、真实 Spark 计算、真实指标报表，可在个人电脑独立复现。",
            chips=["950 万行真实行程", "四层数仓", "66 项自动化测试"])

kpi_cards([
    {"label": "数据规模", "value": "9,554,778 行", "hint": "2024-01 ~ 2024-03 原始行程"},
    {"label": "清洗后明细", "value": "9,184,665 行", "hint": "37 字段 DWD 明细"},
    {"label": "分析查询", "value": "25 条", "hint": "全部真实执行通过"},
    {"label": "质量检查", "value": "22 项", "hint": "8 类检查全部通过"},
])

with panel():
    section("项目定位", "面向城市交通数据的端到端大数据分析平台")
    st.markdown("""
- **数据**：NYC TLC 官方黄色出租车逐笔行程数据（2024 年 1–3 月，约 950 万行）+ 官方区域字典
- **计算**：Apache Spark 4.0.5 / PySpark（local[4]），DataFrame API + Spark SQL
- **仓库**：ODS → DWD → DWS → ADS 四层 Parquet 数据湖，按月分区
- **服务**：SQLite（SQLAlchemy）指标服务表，看板只读查询，保证页面秒开
- **展示**：Streamlit + Plotly 多页面看板，指标全部来自真实查询
- **质量**：8 类数据质量检查、异常隔离区、任务执行日志、性能基准
""")

with panel():
    section("技术栈", "均为本机真实安装并验证通过的版本")
    table([
        {"模块": "数据处理", "技术": "Python 3.11.5、pandas 3.1.2、NumPy 2.4.6"},
        {"模块": "大数据计算", "技术": "Apache Spark 4.0.5、PySpark、Spark SQL"},
        {"模块": "存储格式", "技术": "Parquet（Snappy 压缩）+ 分区表"},
        {"模块": "数据库", "技术": "SQLite + SQLAlchemy 2.1.10（可切换 PostgreSQL）"},
        {"模块": "可视化", "技术": "Streamlit 1.69.0 + Plotly 7.2.0"},
        {"模块": "测试", "技术": "pytest 9.2.0（单元 + 集成 + Spark 真实执行）"},
        {"模块": "运行时", "技术": "JDK 21.0.2、Hadoop winutils（Windows 适配）"},
    ], height=280)

with panel():
    section("分层职责", "每层只做一件事，保证可回溯、可重跑")
    st.markdown("""
| 层 | 目录 | 内容 | 产出 |
|---|---|---|---|
| ODS | `data/ods/ods_yellow_taxi_trips` | 原始 19 字段 + 批次/来源/导入时间 | 按 data_month 分区 |
| DWD | `data/dwd/dwd_trip_detail` | 清洗、去重、类型标准化、区域关联、派生指标（37 字段） | 按 data_month 分区 |
| DWS | `data/dws/dws_*` | 日/月/小时/区域/收入/行程特征/时段 7 张主题汇总表 | 单文件聚合表 |
| ADS | `data/ads/ads_*` | 12 张看板直取的应用指标表 | Parquet + SQLite 服务表 |
""")

with panel():
    section("运行方式", "从零复现全流程")
    st.code("""# 1) 安装依赖
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt

# 2) 下载真实数据（NYC TLC 官方）
python -m ingestion.download --months 2024-01,2024-02,2024-03

# 3) 一键跑通 ODS → DWD → DWS → ADS → SQL → 质量 → 性能
python scripts/run_pipeline.py

# 4) 启动看板
streamlit run dashboard/首页总览.py""", language="bash")

with panel():
    section("已知限制", "如实说明，避免过度承诺")
    st.markdown("""
1. **数据覆盖**：仅 3 个月数据，同比（YoY）分析无上年同月样本，查询可执行但结果为空。
2. **运行模式**：单机 `local[4]`，非真实集群；Spark 的分布式扩展性通过分区与并行度设计体现，
   但未在多节点环境验证。
3. **数据库**：本机无 PostgreSQL 服务，服务层使用 SQLite；`DATABASE_URL` 可直接切换。
4. **地理可视化**：使用区域需求排名与流向矩阵，未引入 GIS 底图（避免额外依赖与网络限制）。
5. **内存约束**：宿主机 16 GB 内存（开发时可用约 3 GB），因此按月份增量处理、限制 shuffle 分区。
""")

note("项目文档位于 <b>docs/</b>：环境检查、架构设计、库表设计、数据字典、ETL 设计、测试报告、"
     "性能报告、部署说明、演示脚本与简历描述。")
footer()
