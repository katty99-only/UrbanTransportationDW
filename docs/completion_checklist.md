# 项目完成度检查表

> 项目：基于 Apache Spark 的城市交通大数据仓库与智能分析平台
> 取证时间：2026-12-24　|　取证方式：`python scripts/verify_checklist.py`（只读，不写业务数据）
> 结果：**14 / 14 项通过**，机读结果见 `reports/completion_check.json`

| # | 检查项 | 状态 | 实测证据 |
|---:|---|:--:|---|
| 1 | 本地开发环境配置成功 | 通过 | Python 3.11.5；pyspark 4.0.5、streamlit 1.69.0、plotly 7.2.0、pandas 3.1.2、pyarrow 26.0.1、pytest 9.2.0、playwright 1.66.1 |
| 2 | 真实交通数据获取成功 | 通过 | NYC TLC 官方公开数据 6 批原始文件，累计 19,109,556 行（yellow_tripdata 2024-01~03 + zone lookup） |
| 3 | ODS 原始数据层完成 | 通过 | 10 个 parquet 分区，9,554,778 行，187.01 MB |
| 4 | DWD 数据清洗层完成 | 通过 | 24 个 parquet 分区，9,184,665 行，860.26 MB；隔离区 370,112 行（3.874%），重复 1 行 |
| 5 | DWS 汇总数据层完成 | 通过 | 7 张汇总表，454 行，0.04 MB |
| 6 | ADS 应用数据层完成 | 通过 | 12 张应用表，445 行，0.04 MB；总营收 $252,294,028.17 |
| 7 | PySpark 真实计算成功 | 通过 | `task_log` 记录 11 次 Spark 构建任务（ods 18.5 s / dwd 100.0 s / dws 25.9 s / ads 23.0 s），状态均 success |
| 8 | 至少 20 个 SQL 查询通过 | 通过 | 25 个查询、50 次执行全部 success，最近一轮 25 条合计 43.1 s，结果落盘 `reports/sql_results/*.csv` |
| 9 | 数据质量监控完成 | 通过 | 最新批次 `qc_20261223_234225`：22/22 通过（字段完整性、类型、唯一性、分层守恒、数值合理性、数值一致 6 类） |
| 10 | 交互式分析平台完成 | 通过 | 9 个页面（首页/数据管理/ETL/数据仓库/SQL/时空/质量/性能/说明），8501 端口在监听，9 张页面截图 |
| 11 | 性能对比实验完成 | 通过 | 1 个月：Pandas 0.16 s vs PySpark 0.95 s（5.82×）；3 个月：0.55 s vs 0.87 s（1.58×）；峰值内存 424 / 1356 / 939 / 1469 MB |
| 12 | 自动化测试通过 | 通过 | 6 个测试文件，`pytest -q` 66 项全绿（session 级真实 SparkSession） |
| 13 | 本地部署成功 | 通过 | Streamlit 常驻 `http://localhost:8501`，`/` 与各子页面 HTTP 200，启动脚本 `scripts/start_app.py` |
| 14 | 项目文档和演示材料完成 | 通过 | `docs/` 11 篇（架构、库设计、ETL、数据字典、性能、测试、部署、环境、演示脚本、简历条目、UI 升级）+ README / PROJECT_PROGRESS / DEVELOPMENT_LOG |

## 关键口径（避免与旧文档混淆）

- **性能**：耗时取 3 次中位数、内存取 3 次峰值最大值；报告中的旧值 17.11× / 1.93× 已作废。
- **数据范围**：真实数据仅 2024-01-01 ~ 2024-03-31（91 天），所有指标与看板均基于该窗口，无模拟数据。
- **性能结论**：在单机 `local[4]`、300 万行以内的规模下，Pandas 优于 PySpark；Spark 的优势在于横向扩展与容错，而非单机小数据吞吐。

## 复核命令

```powershell
$env:PYTHONUTF8="1"; $env:PYTHONPATH="D:\项目制作\UrbanTransportationDW"
.\.venv\Scripts\python.exe scripts\verify_checklist.py    # 14 项自动取证
.\.venv\Scripts\python.exe -m pytest -q                   # 66 项回归
.\.venv\Scripts\python.exe scripts\capture_dashboard.py --width 1600 --height 1000 --out reports/screenshots_v2
```
