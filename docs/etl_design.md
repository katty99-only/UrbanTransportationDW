# ETL 设计文档

## 一、流程总览

```
download.py  → import_data.py  → build_ods.py  → build_dwd.py  → build_dws.py  → build_ads.py  → run_sql.py
(下载+SHA256)   (元数据校验)      (原始入仓)     (清洗+派生)      (主题汇总)       (应用指标)       (分析验证)
                                                                     ↘ quality.py / performance.py
```

每个作业通过 `monitoring.task_log.TaskRecorder` 自动登记 `task_log`：任务编号、起止时间、输入/输出/异常行数、状态、错误信息、参数。

## 二、数据接入

**下载**（`ingestion/download.py`）
- 目标文件已存在且大小匹配则跳过（断点续传）
- 计算 SHA256 与字节数，写入 `data/raw/_manifest.json`：`file_name`、`source_url`、`download_time`、`sha256`、`bytes`、`rows`、`schema_ok`

**校验**（`ingestion/import_data.py`）
- 用 pyarrow 只读元数据：列名集合与 19 列标准 schema 比对（`all_schema_ok`）
- 逐文件读取列统计，输出 `reports/raw_validation.json`
- 观察到的原始问题：`tpep_pickup_datetime` 最小值早于 2002-12-31，说明原始数据含错年记录，必须清洗

## 三、清洗规则（`etl/clean.py`，R1–R9）

| 编号 | 规则 | 判定条件 | 阈值配置 |
|---|---|---|---|
| R1 | REQUIRED_NULL | 关键字段为空（上下车时间、距离、金额、区域 ID） | `REQUIRED_NOT_NULL` |
| R2 | INVALID_TIME_ORDER | 下车时间 ≤ 上车时间 | — |
| R3 | PICKUP_OUT_OF_MONTH | 上车时间不属于该文件所属数据月份 | `[month_start, next_month_start)` |
| R4 | DURATION_OUT_OF_RANGE | 行程时长 < 1 分钟 或 > 300 分钟 | `MIN/MAX_DURATION_MIN` |
| R5 | DISTANCE_OUT_OF_RANGE | 里程 ≤ 0 或 > 100 mile | `MAX_TRIP_DISTANCE` |
| R6 | AMOUNT_OUT_OF_RANGE | 总金额 ≤ 0 或 > 1000 美元，或票价 > 总金额 | `MAX_TOTAL_AMOUNT` |
| R7 | PASSENGER_OUT_OF_RANGE | 乘客数 < 0 或 > 6 | `MAX_PASSENGER_COUNT` |
| R8 | INVALID_LOCATION | 上下车区域 ID 不在 1–265 合法范围 | `ZONE_ID_RANGE` |
| R9 | DUPLICATE | `trip_id` 重复 | — |

设计要点：

1. **异常不删除，只隔离。** 命中任一规则的行写入 `data/quarantine/yellow_taxi_rejects` 并追加 `reject_reason`（多规则命中时以 `;` 拼接），保留全部原始字段，供复查与规则调参。
2. **空值不等于异常。** `passenger_count` 有 751,962 行（7.9%）为空，是 TLC 未采集而非脏数据，因此 R7 只剔除越界值（最终仅 19 行），空值行在 DWD 中保留为 NULL 并在质量报告中披露。
3. **R3 必须严格按月。** 早期版本允许月份边界 ±1 天，导致 2023-12 与 2024-04 的少量记录流入，DWS 月度汇总出现 5 个月、日汇总出现 93 天。收紧为"上车时间必须落在该数据月份内"后，月份数回归 3、天数回归 91。
4. **规则顺序固定、可审计。** 每个规则以布尔列列表形式表达，最后一次性 `when(...)` 归因，避免多次 filter 造成重复扫描。

## 四、转换与派生（`etl/transform.py`）

| 派生字段 | 计算方式 |
|---|---|
| `trip_id` | `sha2(concat_ws('|', VendorID, pickup, dropoff, pu, do, total_amount), 256)` |
| `duration_min` | `(dropoff - pickup) / 60`，秒级精度 |
| `avg_speed_mph` | `trip_distance / (duration_min / 60)`，过滤除零 |
| `tip_ratio` | `tip_amount / nullif(total_amount - tip_amount, 0)`，即小费占基础费用比 |
| `weekday_num` | Spark `dayofweek`(1=周日) 转 ISO(1=周一)：`(dayofweek + 5) % 7 + 1` |
| `weekday_name` | 中文星期映射 |
| `is_weekend` | `weekday_num >= 6` |
| `time_period` | 按 `TIME_PERIOD_BOUNDS` 映射为 凌晨/早高峰/平峰/晚高峰/夜间 |
| `is_airport_trip` | 上下车区域 ID ∈ {132 JFK, 138 LaGuardia, 1 Newark} |
| `pu_zone/pu_borough/do_zone/do_borough` | `broadcast(taxi_zone_lookup)` 关联，避免 shuffle |

## 五、分层校验（`etl/validate.py`）

- 数量守恒：`ODS 行数 = DWD 行数 + 隔离行数 + 去重行数`，差额必须为 0
- 时间范围：DWD 的 `pickup_date` 必须落在 `data_month` 覆盖区间
- 字段完整：DWD 输出列数与 `DWD_COLUMNS` 一致
- 每层写入后回读 `count()` 与分区清单，结果写入构建报告 JSON

## 六、实际执行结果

| 环节 | 输入 | 输出 | 异常 | 耗时 |
|---|---|---|---|---|
| 下载 | — | 3 个 Parquet + 1 CSV（160.4 MB） | — | 见 `_manifest.json` |
| ODS | 9,554,778 | 9,554,778 | 0 | 约 32 s |
| DWD | 9,554,778 | 9,184,665 | 370,112（3.873%），重复 1 | 见 `reports/etl_cleaning_report.json` |
| DWS | 9,184,665 | 454（7 张表） | — | 约 30 s |

DWD 异常原因分布（真实统计）：

| 原因 | 行数 | 占比 |
|---|---|---|
| DISTANCE_OUT_OF_RANGE | 165,918 | 1.736% |
| AMOUNT_OUT_OF_RANGE | 118,466 | 1.240% |
| DURATION_OUT_OF_RANGE | 82,853 | 0.867% |
| INVALID_TIME_ORDER | 2,801 | 0.029% |
| PASSENGER_OUT_OF_RANGE | 19 | 0.0002% |
| PICKUP_OUT_OF_MONTH | 9 | 0.0001% |

## 七、踩坑与修复记录

1. **`dwd.cache()` 触发 OOM**：900 万行 × 37 列缓存超出 2g driver 堆。修复为每张汇总表独立扫描 Parquet，靠 Catalyst 列裁剪。
2. **月份边界污染**：R3 窗口过宽导致 DWS 月份数错误。修复为严格同月窗口。
3. **重复率阈值**：第一版把空乘客数当异常，剔除率 10.4%，属过度清洗。改为"空值保留、越界剔除"后异常率回归 3.873%。

以上三项均已写入 `DEVELOPMENT_LOG.md`。
