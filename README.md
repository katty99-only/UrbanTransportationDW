# 基于 Apache Spark 的城市交通大数据仓库设计与智能分析平台

**Urban Transportation Big Data Warehouse & Analytics Platform**

基于纽约 TLC 官方 Yellow Taxi 真实出行数据（2024 年 1–3 月，9,554,778 行），用 Apache Spark 构建 ODS → DWD → DWS → ADS 四层数据仓库，配合 25 条可执行 SQL 分析与 Streamlit + Plotly 交互式看板，并带有数据质量监控、任务日志与 Pandas/PySpark 性能实测。

## 一、核心数据（全部为真实计算结果）

| 指标 | 数值 |
|---|---|
| 原始数据量 | 9,554,778 行（2024-01 ~ 2024-03，160.4 MB） |
| DWD 有效明细 | 9,184,665 行（异常隔离 370,112 行 / 3.873%） |
| 总营收 | $252,294,028.17 |
| 单均金额 / 里程 / 时长 | $27.47 / 3.31 mile / 16.3 min |
| 平均速度 | 12.17 mph |
| 机场行程占比 | 17.28% |
| 小费率（小费/基础费） | 12.2% |
| DWS 汇总表 | 7 张，454 行 |
| ADS 应用表 | 12 张，全部写入 SQLite |
| 分析 SQL | 25 条，全部真实执行 |

## 二、技术栈

| 类别 | 选型 |
|---|---|
| 计算引擎 | Apache Spark 4.0.5 / PySpark（`local[4]`，driver 2g，AQE 开启） |
| 存储 | Parquet（Snappy）+ 按 `data_month` 分区 |
| 数据服务 | SQLite + SQLAlchemy（`DATABASE_URL` 可切换 PostgreSQL） |
| 可视化 | Streamlit 1.69 + Plotly 7.2 |
| 测试 | pytest 9.2（含 session 级真实 SparkSession） |
| 配置管理 | python-dotenv + `config/settings.py` |

## 三、目录结构

```
UrbanTransportationDW/
├── README.md / PROJECT_PROGRESS.md / DEVELOPMENT_LOG.md
├── requirements.txt / .env.example / .gitignore / pytest.ini
├── config/          settings.py, logging_config.py
├── data/            raw/ ods/ dwd/ dws/ ads/ quarantine/
├── ingestion/       download.py, import_data.py
├── etl/             clean.py, transform.py, validate.py
├── spark/           session.py, jobs/{build_ods,build_dwd,build_dws,build_ads}.py
├── warehouse/       schema/, dictionary/, lineage/lineage.json
├── sql/             dwd/(18), dws/(7), ads/(12)
├── analytics/       overview.py, temporal.py, spatial.py, revenue.py
├── dashboard/       首页总览.py, components.py, data.py, pages/(8)
├── monitoring/      task_log.py, quality.py, performance.py
├── tests/           test_ingestion/etl/warehouse/spark/sql/dashboard.py
├── docs/            architecture, database_design, data_dictionary, etl_design,
│                    environment_check, test_report, performance_report,
│                    deployment, demo_video_script, resume_bullet
├── reports/         etl_cleaning_report.json, dws_build_report.json,
│                    sql_catalog.md, sql_results/, quality/, performance/, screenshots/
└── scripts/         run_pipeline.py, run_sql.py, run_quality.py, run_performance.py,
                     start_app.py, init_project.py, build_analysis_sql.py
```

## 四、快速开始

```powershell
cd D:\项目制作\UrbanTransportationDW
.venv\Scripts\Activate.ps1
$env:PYTHONUTF8="1"; $env:PYTHONPATH=(Get-Location).Path

# 一键跑完整管道（下载→校验→ODS→DWD→DWS→ADS→SQL→质量）
python scripts\run_pipeline.py

# 单独执行某层
python -m spark.jobs.build_ods
python -m spark.jobs.build_dwd
python -m spark.jobs.build_dws
python -m spark.jobs.build_ads

# 分析 SQL / 质量 / 性能 / 测试 / 看板
python scripts\run_sql.py
python scripts\run_quality.py
python scripts\run_performance.py
python -m pytest -q
python scripts\start_app.py            # http://localhost:8501
```

**Windows 前置条件**（本项目已配置，换机需重做）：
- `SPARK_HOME` 指向 pyspark 包的**短路径**（本项目用 junction `C:\spark`），否则 278 个 jar 的 `-cp` 超出命令行长度限制
- `HADOOP_HOME=C:\hadoop`，`bin` 下有 `winutils.exe` + `hadoop.dll`
- `java.library.path` / `JAVA_TOOL_OPTIONS` 必须使用**正斜杠** `C:/hadoop/bin`

详见 `docs/environment_check.md`。

## 五、四层数据仓库

| 层 | 表 | 粒度 | 行数 |
|---|---|---|---|
| ODS | `ods_yellow_taxi_trips` | 原始一行一行程 | 9,554,778 |
| DWD | `dwd_trip_detail` | 清洗 + 37 派生字段 | 9,184,665 |
| 隔离 | `yellow_taxi_rejects` | 命中规则的行 + 原因 | 370,112 |
| DWS | `dws_daily/monthly/hourly/zone/revenue/trip_characteristics/time_period` | 日/月/小时/区域/支付/距离×时长/时段 | 454 |
| ADS | `ads_*` 12 张 | 面向前端的应用指标 | 见 `reports/` |

清洗规则 R1–R9（必填空值、时间倒挂、跨月、时长越界、里程越界、金额越界、乘客数越界、非法区域、重复）见 `docs/etl_design.md`。**异常数据一律隔离留档，不删除。**

## 六、数据来源与合规

- 来源：[NYC TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) 官方公开数据，无版权限制
- 下载清单（含 URL、时间、SHA256、行数）：`data/raw/_manifest.json`
- 本仓库不包含原始数据文件，需按 `scripts/run_pipeline.py` 自行下载

## 七、文档索引

| 文档 | 内容 |
|---|---|
| `docs/environment_check.md` | 环境清单、3 个 Windows 阻塞问题与解法、验证记录 |
| `docs/architecture.md` | 架构图、技术选型理由、模块职责、资源约束 |
| `docs/database_design.md` | 四层表结构、字段分组、元数据库设计 |
| `docs/etl_design.md` | 清洗规则、派生逻辑、分层校验、踩坑记录 |
| `docs/data_dictionary.md` | 真实 schema 生成的字段字典 |
| `docs/test_report.md` | 测试用例与结果 |
| `docs/performance_report.md` | Pandas vs PySpark 实测 |
| `docs/ui_upgrade.md` | 看板视觉规范、逐页改造清单与回归结果 |
| `docs/deployment.md` | 本机部署与换机重部署步骤 |
| `docs/demo_video_script.md` | 演示视频分镜脚本 |
| `docs/resume_bullet.md` | 可写入简历的项目描述 |

## 八、界面截图

改造后截图（1600×1000 视口，真实业务数据）：

| 页面 | 截图 |
|---|---|
| 首页总览 | `reports/screenshots_v2/01_首页总览.png` |
| 数据管理 | `reports/screenshots_v2/02_数据管理.png` |
| ETL 任务 | `reports/screenshots_v2/03_ETL任务.png` |
| 数据仓库 | `reports/screenshots_v2/04_数据仓库.png` |
| SQL 分析中心 | `reports/screenshots_v2/05_SQL分析中心.png` |
| 时空分析 | `reports/screenshots_v2/06_时空分析.png` |
| 数据质量 | `reports/screenshots_v2/07_数据质量.png` |
| 性能与监控 | `reports/screenshots_v2/08_性能与监控.png` |
| 项目说明 | `reports/screenshots_v2/09_项目说明.png` |

其他截图目录：`reports/screenshots_v2/tall/`（1600×2400 整页）、`reports/screenshots_v2/narrow1280/`（1280×900 窄屏）、
`reports/ui_compare/`（改造前后逐页对比 + 九页总览）；改造前基线保留在 `reports/screenshots/`。
UI 视觉规范与升级说明见 `docs/ui_upgrade.md`。

## 九、验证结果

| 验收项 | 结果 |
|---|---|
| 下载与校验 | 3 个月 Parquet + 区域维表，SHA256 清单，19 列 schema 一致 |
| 四层建仓 | ODS 9,554,778 → DWD 9,184,665 → DWS 454 → ADS 12 表，全部落盘 |
| 数量守恒 | ODS = DWD + 隔离(370,112) + 去重(1)，差额 0 |
| 25 条 SQL | 25/25 成功，总耗时 43.1 s（全量数据） |
| 数据质量 | 22 项检查全部通过（100%） |
| 自动化测试 | 66 个用例全部通过 |
| 看板 | 11 个页面/视图，全部直连 ADS 表 |

## 十、已知限制

- 仅 3 个月数据，同比（YoY）分析无对照年份，A18 会返回空结果（SQL 内已注明）
- 本机未安装 PostgreSQL，服务层使用 SQLite；切换只需改 `DATABASE_URL`
- `local[4]` 单机模式，Spark 优势主要体现在列裁剪与并行聚合，绝对加速比受限于可用内存（详见 `docs/performance_report.md` 实测）

