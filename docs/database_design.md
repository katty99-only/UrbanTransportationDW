# 数据库与数据仓库设计

## 一、存储布局

| 层 | 物理位置 | 格式 | 分区 | 当前数据量 |
|---|---|---|---|---|
| 原始 | `data/raw/*.parquet`、`taxi_zone_lookup.csv` | Parquet/CSV | 无（每文件一个月） | 9,554,778 行 / 160.4 MB |
| ODS | `data/ods/ods_yellow_taxi_trips` | Parquet | `data_month` | 9,554,778 行 |
| DWD | `data/dwd/dwd_trip_detail` | Parquet | `data_month` | 9,184,665 行 |
| 隔离区 | `data/quarantine/yellow_taxi_rejects` | Parquet | `data_month` | 370,112 行 |
| DWS | `data/dws/dws_*`（7 张） | Parquet | 无（结果集小） | 454 行 |
| ADS | `data/ads/ads_*`（12 张） | Parquet | 无 | 见构建报告 |
| 服务库 | `metadata/utdw.db` | SQLite | — | ADS 指标表 + 6 张元数据表 |

分区只到月，不按天：仅 3 个月数据下按天分区会产生 91 个目录、每目录若干小文件，读放大严重，属典型过度分区。

## 二、ODS 层：`ods_yellow_taxi_trips`

原始 19 个字段原样保留（`VendorID`、`tpep_pickup_datetime`、`tpep_dropoff_datetime`、`passenger_count`、`trip_distance`、`RatecodeID`、`store_and_fwd_flag`、`PULocationID`、`DOLocationID`、`payment_type`、`fare_amount`、`extra`、`mta_tax`、`tip_amount`、`tolls_amount`、`improvement_surcharge`、`total_amount`、`congestion_surcharge`、`Airport_fee`），追加 5 个治理字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `data_month` | string | 数据所属月份（`YYYY-MM`），同时作为分区键 |
| `source_file` | string | 原始文件名 |
| `source_url` | string | 官方下载地址 |
| `batch_id` | string | 导入批次号，对应 `metadata.ingest_batches` |
| `ingested_at` | timestamp | 入库时间 |

ODS 不做任何值修改，符合"原始层只追加、不改写"原则。

## 三、DWD 层：`dwd_trip_detail`（37 字段）

**主键/业务键**：`trip_id` = `sha2(concat_ws('|', VendorID, pickup, dropoff, pu, do, total_amount), 256)`，用于业务唯一性校验与去重。

**字段分组**

| 分组 | 字段 |
|---|---|
| 标识 | `trip_id`、`data_month`、`vendor_id`、`ratecode_id`、`store_and_fwd_flag` |
| 时间（原始） | `pickup_datetime`、`dropoff_datetime` |
| 时间（派生） | `pickup_date`、`trip_year`、`trip_month`、`trip_hour`、`weekday_num`(ISO 1=周一)、`weekday_name`、`is_weekend`、`time_period` |
| 行程度量 | `trip_distance`、`passenger_count`、`duration_min`、`avg_speed_mph` |
| 金额 | `fare_amount`、`extra`、`mta_tax`、`tip_amount`、`tolls_amount`、`improvement_surcharge`、`congestion_surcharge`、`airport_fee`、`total_amount`、`tip_ratio` |
| 地理 | `pu_location_id`、`do_location_id`、`pu_zone`、`pu_borough`、`do_zone`、`do_borough` |
| 业务标记 | `is_airport_trip`、`payment_type` |

`time_period` 取值：凌晨(0–6)、早高峰(6–10)、平峰(10–16)、晚高峰(16–20)、夜间(20–24)；`weekday_name` 为中文（周一…周日）。

## 四、DWS 层（7 张主题表）

| 表 | 粒度 | 主要度量 |
|---|---|---|
| `dws_daily_summary` | 日期 × 星期 | trip_count、total_revenue、avg_fare、avg_distance、avg_duration、avg_speed、total_passengers、airport_trip_count、tip_total |
| `dws_monthly_summary` | 年-月 | trip_count、total_revenue、avg_distance、avg_duration、avg_speed、avg_fare、active_days、avg_passengers、month_label |
| `dws_hourly_pattern` | 小时 × 工作日/周末 | trip_count、avg_revenue、avg_duration、avg_speed、avg_distance、avg_tip_ratio |
| `dws_zone_summary` | 上车区域 | trip_count、total_revenue、avg_distance、avg_duration、avg_speed、airport_trip_count、demand_rank |
| `dws_revenue_summary` | 支付方式 | trip_count、total_revenue、tip_total、avg_fare、avg_tip_ratio、revenue_share_pct |
| `dws_trip_characteristics` | 距离桶 × 时长桶 | trip_count、avg_revenue、avg_speed、avg_passengers、share_pct |
| `dws_time_period_summary` | 时段 × 工作日/周末 | trip_count、avg_speed、avg_duration、total_revenue、avg_revenue |

## 五、ADS 层（12 张应用表）

`ads_kpi_overview`、`ads_daily_trend`、`ads_monthly_trend`、`ads_hourly_demand`、`ads_peak_periods`、`ads_zone_ranking`、`ads_weekday_vs_weekend`、`ads_payment_mix`、`ads_distance_distribution`、`ads_demand_heatmap`、`ads_top_routes`、`ads_borough_flow`。

构建方式：`spark/jobs/build_ads.py` 注册 DWS/DWD 临时视图 → 执行 `sql/ads/*.sql` → 结果写 `data/ads/<表名>`，同时 `write_serving_table()` 落 SQLite 供看板查询。

## 六、元数据与服务库（`metadata/utdw.db`）

| 表 | 用途 |
|---|---|
| `dataset_registry` | 数据集登记（来源、许可证、字段数、行数） |
| `ingest_batches` | 每次导入的批次号、文件、行数、SHA256、时间 |
| `task_log` | 任务编号、起止时间、输入/输出/异常行数、状态、错误信息、参数 |
| `quality_results` | 质量检查项、期望、实际、是否通过、详情 |
| `sql_results` | 25 条分析 SQL 的执行记录、耗时、结果行数 |
| `performance_results` | Pandas/PySpark 基准数据 |
| `ads_*` | ADS 指标表（看板直读） |

切换 PostgreSQL：修改 `.env` 的 `DATABASE_URL` 为 `postgresql+psycopg://user:pwd@host/db` 即可，模型层由 SQLAlchemy 统一声明，无需改代码。
