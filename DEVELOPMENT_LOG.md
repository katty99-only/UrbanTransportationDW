# 开发日志

> 按轮次记录实际开发过程、代码变更、测试结果与修复情况。

---

## 第 1 轮：环境检查与 Windows Spark 适配（2026-12-23）

**目标**：确认本机可跑 Spark，锁定依赖版本。

**环境实测**

| 项 | 值 |
|---|---|
| OS | Windows 11 家庭中文版 10.0.22631 |
| CPU | i5-1240P（12 核 16 线程） |
| 内存 | 15.7 GB（开发期间可用约 1.8–4 GB） |
| 磁盘 | C: 120 GB（空闲 13.7 GB）／D: 337.2 GB（空闲 118.2 GB） |
| Python | 3.11.5（venv） |
| JDK | 21.0.2（`D:\jdk\jdk-21.0.2`） |
| Git | 2.56.0 |
| PostgreSQL | 无（未安装 psql，无服务） |

**变更**
- 创建 `D:\项目制作\UrbanTransportationDW` 与完整目录骨架、`.venv`
- `requirements.txt` 固定版本：pyspark 4.0.5 / pandas 3.1.2 / numpy 2.4.6 / pyarrow 26.0.1 / SQLAlchemy 2.1.10 / streamlit 1.69.0 / plotly 7.2.0 / python-dotenv 1.2.4 / requests 2.34.2 / psutil 7.2.2 / pytest 9.2.0

**问题与修复（三个 Windows 坑）**
1. `ClassNotFoundException: org.apache.spark.deploy.SparkSubmit` — Windows 命令行长度上限被 278 个 jar 的 `-cp` 撑爆。→ 建立 junction `C:\spark` 指向 venv 内 pyspark，`.env` 设 `SPARK_HOME=C:\spark`。
2. `HADOOP_HOME and hadoop.home.dir are unset` → 下载 Hadoop 3.3.6 的 `winutils.exe` + `hadoop.dll` 至 `C:\hadoop\bin`。
3. `UnsatisfiedLinkError: NativeIO$Windows.access0` — 真因是 `-Djava.library.path=C:\hadoop\bin` 中反斜杠被 Java 属性语法吞掉，实际值变成 `C:hadoopbin`（用 `System.getProperty("java.library.path")` 打印确认）。→ 全部改正斜杠 `C:/hadoop/bin`，同步写 `JAVA_TOOL_OPTIONS` 与 `spark.driver/executor.extraLibraryPath`。

**验证**：`df.write.parquet` + 回读 + `spark.sql` 全通（4.0.5 / local[4] / Java 21.0.2）。

**决策**：本机无 PostgreSQL，数据服务层用 SQLite + SQLAlchemy，`DATABASE_URL` 可一键切 PostgreSQL。理由：零运维、单文件、演示无需额外服务；SQLAlchemy 模型层不变。

---

## 第 2 轮：数据获取与 ODS（2026-12-23）

**变更**
- `ingestion/download.py`：断点跳过、SHA256、`_manifest.json`
- `ingestion/import_data.py`：pyarrow 元数据校验 → `reports/raw_validation.json`
- `spark/jobs/build_ods.py`：19 原始字段 + 5 治理字段，按 `data_month` 分区

**结果**
- 文件：yellow_tripdata_2024-01（2,964,624 行）/ 2024-02（3,007,526）/ 2024-03（3,582,628）+ taxi_zone_lookup.csv，合计 160.4 MB，`all_schema_ok=true`
- ODS：9,554,778 行，耗时约 32 s
- 观察：原始 `tpep_pickup_datetime` 最小值为 2002-12-31，确认原始含错年记录（ODS 不做修改，交由 DWD 处理）

---

## 第 3 轮：DWD 清洗（第一版，异常率 10.4%）与修正

**变更**
- `etl/clean.py` R1–R9 规则 + 异常隔离
- `etl/transform.py` 37 列派生 + 区域 broadcast join
- `spark/jobs/build_dwd.py`

**问题**：第一版剔除 997,008 行（10.445%），其中 `PASSENGER_OUT_OF_RANGE` 占 6.572%（627,960 行）。

**排查**：`passenger_count` 空值 751,962 行（7.9%，TLC 未记录），0 值 105,931 行。空值属"未采集"而非"不合理"。

**修复**：R7 只剔除 `<0` 或 `>6`（实际命中 19 行）；空值保留并在质量报告披露。

**结果**：9,554,778 → 9,184,711（异常 3.873%，重复 1）。

---

## 第 4 轮：DWS 首次构建 OOM 与修复

**问题**：`java.lang.OutOfMemoryError: Java heap space`。

**定位**：`dwd.cache()` 尝试缓存 918 万行 × 37 列，2g driver 堆无法承载。

**修复**：移除 `cache()/unpersist()`，改为每张汇总表独立扫描 Parquet（Catalyst 自动列裁剪）。代码注释记录该经验。

**结果**：7 张表构建成功，454 行，耗时约 30 s。但发现月度汇总出现 5 个月、日度 93 天。

---

## 第 5 轮：月份边界修正与 DWD/DWS 重跑

**问题**：R3 允许数据月份 ±1 天窗口，混入 2023-12 与 2024-04 的少量记录。

**修复**：R3 收紧为 `[month_start, next_month_start)`，docstring 与注释同步更新。

**结果（最终口径）**
- DWD：9,554,778 → **9,184,665**，异常 **370,112（3.873%）**，重复 1，数量守恒差额 0
- 异常分布：DISTANCE 165,918 / AMOUNT 118,466 / DURATION 82,853 / TIME_ORDER 2,801 / PASSENGER 19 / PICKUP_OUT_OF_MONTH 9
- DWS：daily 91 / monthly 3 / hourly 48 / zone 261 / revenue 5 / trip_characteristics 36 / time_period 10 = **454 行**

---

## 第 6 轮：ADS 应用层

**变更**
- `sql/ads/*.sql` 12 个应用构建 SQL
- `spark/jobs/build_ads.py`：注册 DWS/DWD 视图 → 逐条执行 → `coalesce(1)` 写 `data/ads/` + `write_serving_table` 落 SQLite

**结果**（12 张表全部成功）

| 表 | 行数 |
|---|---|
| ads_kpi_overview | 1 |
| ads_daily_trend | 91 |
| ads_monthly_trend | 3 |
| ads_hourly_demand | 48 |
| ads_peak_periods | 5 |
| ads_zone_ranking | 30 |
| ads_weekday_vs_weekend | 2 |
| ads_payment_mix | 5 |
| ads_distance_distribution | 6 |
| ads_demand_heatmap | 168（7×24） |
| ads_top_routes | 25 |
| ads_borough_flow | 61 |

**核心 KPI（真实计算值）**：总行程 9,184,665；总收入 $252,294,028.17；单均 $27.47；平均里程 3.31 mi；平均时长 16.3 min；平均速度 12.17 mph；机场行程占比 17.28%；小费率 12.2%；覆盖 2024-01-01 至 2024-03-31（91 天）。

**观察**：月度环比 2 月 +1.12%、3 月 +18.54%（2 月为闰年 29 天且天数少）。

---

## 第 7 轮：25 条分析 SQL（进行中）

**变更**
- `scripts/build_analysis_sql.py` 幂等生成 25 个 SQL 文件（`sql/dwd` 18 条 + `sql/dws` 7 条）
- `scripts/run_sql.py`：注册 11 个临时视图，解析头部元信息（`@id/@name/@layer/@source/@desc`），逐条执行，结果写 `reports/sql_results/`，登记 `metadata.sql_results`，生成 `reports/sql_catalog.md`

**观察**：A01 每日出行量在 918 万行上执行 3.60 s，符合预期。

**结果**：25/25 成功，总耗时 43.1 s，结果 CSV 与 `reports/sql_catalog.md` 落盘。

---

## 第 8 轮：质量检查与时区口径修正

**变更**：`monitoring/quality.py` 新增 22 项检查（8 类），单次聚合完成空值/越界/时间/唯一性统计。

**结果**：22/22 通过。

**发现问题**：报告显示时间范围 `2024-01-01 13:00:00 ~ 2024-04-01 11:59:59`，与数据实际覆盖（01-01 00:00 ~ 03-31 23:59，纽约本地）不符。

**定位**：SQL 字符串口径验证为 `2024-01-01 00:00:00 ~ 2024-03-31 23:59:59`（正确）。根因是 **PySpark 将 TimestampType 转 Python datetime 时使用 JVM 默认时区（Asia/Shanghai），而非 `spark.sql.session.timeZone`（America/New_York）**，导致 +8 小时偏移。这是个容易误导的隐蔽坑。

**修复**：质量检查改为在 SQL 侧 `date_format()` 格式化成字符串后取回，避免 Python 层时区重解释。

---

## 第 9 轮：性能基准（含一次真实失败与修复）

**首次失败**：`ClassCastException: ArrayList cannot be cast to String`。原因 `spark.read.parquet([...])` 传入 Python list，`DataFrameReader.parquet(*paths)` 需要可变参数。改为 `parquet(*paths)` 后通过。

**结果（真实测量）**：

| 规模 | Pandas | PySpark | 倍数 |
|---|---|---|---|
| 1 个月 296 万行 | 0.16 s / 424 MB | 0.95 s / 1.36 GB | 5.82× |
| 3 个月 955 万行 | 0.55 s / 939 MB | 0.87 s / 1.47 GB | 1.58× |

> 口径：耗时取 3 次中位数，内存取 3 次峰值最大值（与 docs/performance_report.md 一致）。

**结论（如实记录）**：本机小数据下 Pandas 更快，Spark 的固定开销随规模从 5.8× 摊薄到 1.6×；未夸大 Spark 性能，限制条件写入 `docs/performance_report.md`。

---

## 第 10 轮：pytest 全量（66 用例）与 7 个测试缺陷修复

**首轮**：多失败。逐项定位与修复：

| 问题 | 根因 | 修复 |
|---|---|---|
| 25 条 SQL 用例全 ERROR（`COLUMN_ALREADY_EXISTS: data_month`） | 测试构造隔离区视图时 `.select("data_month","*")` 重复列 | 去掉多余 select |
| `dwd_sample_df.count()==0` | 样本取原始文件前 2 万行，均为 2002/2003 错年记录；且 pandas→Spark 中转按 JVM 时区重解释时间 | 改为 Spark 直接读 Parquet + 月份窗口过滤后取样 |
| R2 断言 2 != 1 | R4 用例 dropoff==pickup 先命中 R2 | R4 用例改为 10 秒时长 |
| 区域维表断言失败 | 官方 CSV 带引号 | 用 csv 模块解析 |
| `test_dwd_strictly_within_month_window` AnalysisException | 误用 `spark.sql("date_format(...)")` 当列表达式 | 改 `F.date_format` |
| DWD 字段断言缺 data_month | 分区列只在目录名 | 断言排除分区列 |
| ODS 分区目录检查失败 | `build_ods` 写入 `ODS_PATH / ODS_TABLE` 造成同名嵌套 | 修正路径，清理后重建全链路 |

**结果**：66/66 通过。重建过程中 ODS/DWD/DWS/ADS/SQL/质量全部重跑，数据口径未变（DWD 仍为 9,184,665 行 / 3.873%）。

---

## 第 11 轮：看板联调与 6 个展示缺陷修复

| 现象 | 修复 |
|---|---|
| 侧边栏首项显示 "app" | 入口文件改名 `dashboard/首页总览.py`，同步 `start_app.py`、README、部署文档 |
| KPI「总营收」数字换行 | 新增 `fmt_money()` → `$252.3M`，精确值放 hint |
| 数据质量页 `KeyError: 'table'` | ORM 字段为 `table_name`，修正取列与错误文案 |
| 性能页内存列显示字节 | 展示前 `/2**20` |
| SQL 中心显示 50 条（重复执行累积） | 数据层按 `query_id` 取最近一次执行 |
| 数据管理页累计行数翻倍 | 汇总口径改为每文件取最近批次 + 说明 |

**截图**：8 张核心页面截图落盘 `reports/screenshots/`。

---

## 第 12 轮：文档、数据字典与 Git

**新增文档**：`docs/architecture.md`、`database_design.md`、`etl_design.md`、`test_report.md`、`performance_report.md`、`deployment.md`、`demo_video_script.md`、`resume_bullet.md`、`README.md`、`PROJECT_PROGRESS.md`（本文件持续更新）。

**数据字典**：`warehouse/dictionary/generate_dictionary.py` 从真实 Parquet schema 生成 236 字段 → `docs/data_dictionary.md` + CSV。

**Git**：`git init` + 首次提交（119 个文件）。`.gitignore` 排除 `.venv`、数据湖、元数据库、日志、大体积结果 CSV，保留报告 JSON 与截图作为证据。

**清理**：删除 8 个临时诊断脚本与 2 个 smoke parquet。


---

## 第 13 轮：看板 UI/UX 视觉升级（不重建、不改后端）

**范围**：只改前端呈现层，`etl/`、`spark/`、`analytics/`、`monitoring/`、`sql/`、`tests/`、`data/`、`metadata/utdw.db` 未改动。

**设计系统**：新建 `.streamlit/config.toml`（light / 主色 #2563EB / 底 #F6F8FB）；`dashboard/components.py` 重写为约 500 行的组件库（色彩令牌、CSS、页头/区块/白卡/指标卡/表格/空态/提示/页脚、Plotly 主题、`pad_xaxis`、`pipeline_flow`、`dual_axis_layout`、`dt_short`），9 个页面全部改为调用组件。

**逐页改造**：首页（8 指标卡 + 关键业务结论 + 4 组图表）、数据管理（键值表 + 批次卡 + 校验表）、ETL（4 卡 + 异常/空值并排 + 规则表）、数据仓库（分层卡 + 血缘链路 + 存储横条 + schema）、SQL 中心（筛选 + 明细 + 结果下载）、时空（筛选 + 热力图 + Top20 + 矩阵 + OD）、质量（22 项 + 通过率 + 异常结构 + 历史）、性能（中位数口径 4 卡 + 对比图 + 倍率 + 任务）、项目说明（规模卡 + 分区说明）。

**修掉的缺陷**：侧栏塌成 1px（隐藏 toolbar 过宽）、`show` 漏导入、`height=None` 报错、`fmt_int`/`MUTED`/`pad_xaxis` 漏导入、血缘 `KeyError: 'tables'`、条外数值被裁切、月度 X 轴按日期型渲染、双轴柱被右轴挤占、Sankey 标签重叠、存储 0.0 MB 显示、倍率表空列、数据集注册横向溢出。

**截图与对比**：`scripts/capture_dashboard.py`（Playwright + 本机 Edge）输出 1600×1000 视口、1600×2400 整页、1280×900 窄屏三套截图与 `reports/ui_layout_check.json` 体检；`scripts/make_ui_compare.py` 生成 `reports/ui_compare/` 逐页前后对比与九页总览。

**回归**：`pytest -q` 66 passed（`logs/pytest_ui_upgrade.out`）；9 页 errs / overflow 全空。

**文档**：新增 `docs/ui_upgrade.md`；README 截图索引改为改造后；requirements 补 `playwright==1.66.1`（仅截图脚本用）。
