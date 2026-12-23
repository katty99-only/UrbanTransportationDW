# 系统架构设计

## 一、总体架构

```
数据源层      NYC TLC 官方 Parquet（yellow_tripdata 2024-01~03，9,554,778 行）
              taxi_zone_lookup.csv（265 个区域）
                 │
数据接入层    ingestion/download.py（断点续传、SHA256 校验、下载清单）
              ingestion/import_data.py（pyarrow 元数据校验：列、行数、时间范围）
                 │
ODS 原始层    data/ods/ods_yellow_taxi_trips  （原始 19 字段 + 批次/来源/导入时间）
              Parquet，按 data_month 分区
                 │   PySpark：类型标准化 → 8 条规则打标 → 异常隔离 → 去重 → 派生
DWD 明细层    data/dwd/dwd_trip_detail（37 字段）
              data/quarantine/yellow_taxi_rejects（异常留档，不删除）
                 │   PySpark groupBy 聚合
DWS 汇总层    data/dws/dws_*（7 张主题汇总：日/月/小时/区域/收入/行程特征/时段）
                 │   Spark SQL（sql/ads/*.sql）
ADS 应用层    data/ads/ads_*（12 张应用指标表）
                 │   写入
数据服务层    metadata/utdw.db（SQLite，SQLAlchemy）ADS 指标表 + 元数据/任务/质量/性能
                 │
可视化平台    Streamlit 多页面（8 个页面）+ Plotly 交互图表
```

## 二、技术选型与理由

| 组件 | 选择 | 理由 |
|---|---|---|
| 计算引擎 | Apache Spark 4.0.5 / PySpark | 规格要求真实使用 Spark；Spark 4 支持 JDK 21，DataFrame + Spark SQL 双栈 |
| 存储格式 | Parquet + Snappy | 列裁剪与谓词下推，分析型查询性能好；分区避免小文件膨胀 |
| 分区策略 | DWD/ODS 按 `data_month` | 只有 3 个月数据，按天分区会产生 91 个小文件目录，属过度分区 |
| 数据库 | SQLite（SQLAlchemy） | 本机无 PostgreSQL 服务；SQLite 零运维、单文件、可随时切换 `DATABASE_URL` |
| 可视化 | Streamlit + Plotly | 纯 Python、轻量、交互能力强，适合个人项目本地演示 |
| 测试 | pytest | 支持 session 级 SparkSession 复用，测试真实引擎行为而非 mock |
| 配置 | python-dotenv + settings.py | 阈值集中可审计，环境相关参数（SPARK_HOME/NUM 分区）外置 |

## 三、模块职责

| 模块 | 目录 | 职责 |
|---|---|---|
| 配置 | `config/` | 路径、Spark 参数、数据质量阈值、时段边界、数据库连接 |
| 接入 | `ingestion/` | 下载、校验、批次登记 |
| ETL | `etl/` | `clean.py` 清洗规则、`transform.py` 派生与区域关联、`validate.py` 校验原语 |
| Spark | `spark/` | `session.py` 会话管理（含 Windows 适配），`jobs/` 四个分层构建作业 |
| 仓库 | `warehouse/` | schema 说明、数据字典生成、血缘定义 |
| SQL | `sql/` | `dwd/` 与 `dws/` 下 25 条分析查询，`ads/` 下 12 条应用层构建 SQL |
| 分析服务 | `analytics/` | 面向前端的查询封装（overview/temporal/spatial/revenue） |
| 看板 | `dashboard/` | 8 个页面 + 公共组件 + 数据访问层 |
| 监控 | `monitoring/` | 任务日志、质量检查、性能基准 |
| 测试 | `tests/` | 接入/ETL/仓库/Spark/SQL/看板 6 类测试 |

## 四、运行模式与资源约束

- Spark 以 `local[4]` 运行（宿主 12 核 16 线程，但可用内存仅约 3–4 GB，避免并行度过高导致 GC 抖动）
- Driver 2g、`spark.sql.shuffle.partitions=8`、开启 AQE
- 关键经验：不在 driver 内 `cache` 900 万行 DWD（曾触发 `OutOfMemoryError`），改为逐表扫描 Parquet
- 每个作业独立进程执行，避免 JVM 内存累积

## 五、数据流与血缘

```
raw/*.parquet ──► ods_yellow_taxi_trips ──┬─► dwd_trip_detail ──┬─► dws_daily_summary ──┐
                                          │                      ├─► dws_monthly_summary ├─► ads_* ──► SQLite ──► 看板
                                          │                      ├─► dws_hourly_pattern  │
taxi_zone_lookup.csv ──► (broadcast join) ┘                      ├─► dws_zone_summary    │
                                          │                      ├─► dws_revenue_summary │
                                          └─► yellow_taxi_rejects ├─► dws_trip_characteristics
                                                                  └─► dws_time_period_summary
```

机器可读的血缘定义见 `warehouse/lineage/lineage.json`。
