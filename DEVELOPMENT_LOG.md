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
