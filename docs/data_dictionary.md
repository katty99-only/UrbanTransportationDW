# 数据字典

> 由真实 Parquet schema 自动生成，字段含义为人工维护的语义说明。

## ODS · ods_yellow_taxi_trips

- 存储路径：`data/ods/ods_yellow_taxi_trips`
- 字段数：23　分区数：3

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `VendorID` | int32 | 供应商编码 | 1=Creative Mobile Technologies, 2=VeriFone |
| `tpep_pickup_datetime` | timestamp[us] | 上车时间 | 原始字段，未清洗 |
| `tpep_dropoff_datetime` | timestamp[us] | 下车时间 | 原始字段，未清洗 |
| `passenger_count` | int64 | 乘客数 | 驾驶员录入，可能为空 |
| `trip_distance` | double | 行程距离（英里） | 清洗后 0.1~100 |
| `RatecodeID` | int64 | 费率代码 | 1=标准, 2=JFK, 3=Newark, 4= Nassau/Westchester, 5=谈判价, 6=团体 |
| `store_and_fwd_flag` | string | 离线暂存标记 |  |
| `PULocationID` | int32 | 上车区域 ID | 对应 taxi_zone_lookup LocationID |
| `DOLocationID` | int32 | 下车区域 ID | 对应 taxi_zone_lookup LocationID |
| `payment_type` | int64 | 支付方式代码 |  |
| `fare_amount` | double | 基础车费 |  |
| `extra` | double | 附加费 |  |
| `mta_tax` | double | MTA 税 |  |
| `tip_amount` | double | 小费 |  |
| `tolls_amount` | double | 过路费 |  |
| `improvement_surcharge` | double | 改善附加费 |  |
| `total_amount` | double | 总金额 | 清洗后 0~1000 |
| `congestion_surcharge` | double | 拥堵附加费 |  |
| `Airport_fee` | double | 机场费 | JFK/LGA 机场费用 |
| `source_file` | string | 来源文件 | 原始 Parquet 文件名 |
| `source_url` | string | 来源 URL | 官方下载直链 |
| `batch_id` | string | 导入批次号 | 与 ingest_batches 表对应 |
| `ingested_at` | timestamp[ns] | 导入时间 | ODS 写入时间戳 |

## DWD · dwd_trip_detail

- 存储路径：`data/dwd/dwd_trip_detail`
- 字段数：36　分区数：3

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `trip_id` | string | 行程唯一 ID | 业务主键，SHA2-256 哈希 |
| `vendor_id` | int32 | 供应商编码 | 同 VendorID |
| `pickup_datetime` | timestamp[ns] | 上车时间 | 已标准化为 timestamp |
| `dropoff_datetime` | timestamp[ns] | 下车时间 | 已标准化为 timestamp |
| `passenger_count` | int32 | 乘客数 | 驾驶员录入，可能为空 |
| `trip_distance` | double | 行程距离（英里） | 清洗后 0.1~100 |
| `ratecode_id` | int32 | 费率代码 |  |
| `store_and_fwd_flag` | string | 离线暂存标记 |  |
| `pu_location_id` | int32 | 上车区域 ID |  |
| `do_location_id` | int32 | 下车区域 ID |  |
| `payment_type` | int32 | 支付方式代码 |  |
| `fare_amount` | double | 基础车费 |  |
| `extra` | double | 附加费 |  |
| `mta_tax` | double | MTA 税 |  |
| `tip_amount` | double | 小费 |  |
| `tolls_amount` | double | 过路费 |  |
| `improvement_surcharge` | double | 改善附加费 |  |
| `total_amount` | double | 总金额 | 清洗后 0~1000 |
| `congestion_surcharge` | double | 拥堵附加费 |  |
| `airport_fee` | double | 机场费 |  |
| `pickup_date` | date32[day] | 上车日期 | 派生字段，用于日汇总 |
| `trip_year` | int32 | 上车年份 | 派生字段 |
| `trip_month` | int32 | 上车月份 | 派生字段 |
| `trip_hour` | int32 | 小时 |  |
| `weekday_num` | int32 | 星期序号 |  |
| `weekday_name` | string | 星期 |  |
| `is_weekend` | bool | 是否周末 | 布尔 |
| `time_period` | string | 时段 |  |
| `duration_min` | double | 行程时长（分钟） | 下车-上车 |
| `avg_speed_mph` | double | 平均速度（英里/小时） | 距离/时长 |
| `tip_ratio` | double | 小费占比 | 小费/总金额 |
| `is_airport_trip` | bool | 是否机场行程 | 上车或下车区域属于机场 |
| `pu_zone` | string | 上车区域 |  |
| `pu_borough` | string | 上车行政区 |  |
| `do_zone` | string | 下车区域 |  |
| `do_borough` | string | 下车行政区 |  |

## QUARANTINE · yellow_taxi_rejects

- 存储路径：`data/quarantine/yellow_taxi_rejects`
- 字段数：21　分区数：3

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `VendorID` | int32 | 供应商编码 | 1=Creative Mobile Technologies, 2=VeriFone |
| `tpep_pickup_datetime` | timestamp[ns] | 上车时间 | 原始字段，未清洗 |
| `tpep_dropoff_datetime` | timestamp[ns] | 下车时间 | 原始字段，未清洗 |
| `passenger_count` | int32 | 乘客数 | 驾驶员录入，可能为空 |
| `trip_distance` | double | 行程距离（英里） | 清洗后 0.1~100 |
| `RatecodeID` | int32 | 费率代码 | 1=标准, 2=JFK, 3=Newark, 4= Nassau/Westchester, 5=谈判价, 6=团体 |
| `store_and_fwd_flag` | string | 离线暂存标记 |  |
| `PULocationID` | int32 | 上车区域 ID | 对应 taxi_zone_lookup LocationID |
| `DOLocationID` | int32 | 下车区域 ID | 对应 taxi_zone_lookup LocationID |
| `payment_type` | int32 | 支付方式代码 |  |
| `fare_amount` | double | 基础车费 |  |
| `extra` | double | 附加费 |  |
| `mta_tax` | double | MTA 税 |  |
| `tip_amount` | double | 小费 |  |
| `tolls_amount` | double | 过路费 |  |
| `improvement_surcharge` | double | 改善附加费 |  |
| `total_amount` | double | 总金额 | 清洗后 0~1000 |
| `congestion_surcharge` | double | 拥堵附加费 |  |
| `Airport_fee` | double | 机场费 | JFK/LGA 机场费用 |
| `reject_reason` | string | 隔离原因 | 异常分类编码 |
| `quarantined_at` | timestamp[ns] | 隔离时间 |  |

## DWS · dws_daily_summary

- 存储路径：`data/dws/dws_daily_summary`
- 字段数：13　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `pickup_date` | date32[day] | 上车日期 | 派生字段，用于日汇总 |
| `weekday_name` | string | 星期 |  |
| `weekday_num` | int32 | 星期序号 |  |
| `is_weekend` | bool | 是否周末 | 布尔 |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `total_revenue` | double | 总营收 |  |
| `avg_fare` | double | 平均基础车费 |  |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `total_passengers` | int64 | 乘客总量 | sum(passenger_count) |
| `airport_trip_count` | int64 | 机场行程量 |  |
| `tip_total` | double | 小费总额 |  |

## DWS · dws_hourly_pattern

- 存储路径：`data/dws/dws_hourly_pattern`
- 字段数：8　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `trip_hour` | int32 | 小时 |  |
| `day_type` | string | 日类型 | 工作日/周末 |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `avg_revenue` | double | 平均营收 |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_tip_ratio` | double | 平均小费占比 |  |

## DWS · dws_monthly_summary

- 存储路径：`data/dws/dws_monthly_summary`
- 字段数：11　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `trip_year` | int32 | 上车年份 | 派生字段 |
| `trip_month` | int32 | 上车月份 | 派生字段 |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `total_revenue` | double | 总营收 |  |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `avg_fare` | double | 平均基础车费 |  |
| `active_days` | int64 | 有数据天数 |  |
| `avg_passengers` | double | 平均乘客数 |  |
| `month_label` | string | 月份标签 | YYYY-MM |

## DWS · dws_revenue_summary

- 存储路径：`data/dws/dws_revenue_summary`
- 字段数：8　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `payment_type` | int32 | 支付方式代码 |  |
| `payment_label` | string | 支付方式名称 | 中文映射 |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `total_revenue` | double | 总营收 |  |
| `tip_total` | double | 小费总额 |  |
| `avg_fare` | double | 平均基础车费 |  |
| `avg_tip_ratio` | double | 平均小费占比 |  |
| `revenue_share_pct` | double | 营收占比（%） |  |

## DWS · dws_time_period_summary

- 存储路径：`data/dws/dws_time_period_summary`
- 字段数：7　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `time_period` | string | 时段 |  |
| `day_type` | string | 日类型 | 工作日/周末 |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `total_revenue` | double | 总营收 |  |
| `avg_revenue` | double | 平均营收 |  |

## DWS · dws_trip_characteristics

- 存储路径：`data/dws/dws_trip_characteristics`
- 字段数：7　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `distance_bucket` | string | 距离分桶 | 0-1/1-3/3-5/5-10/10-20/20+ |
| `duration_bucket` | string | 时长分桶 | 0-5/5-10/10-20/20-40/40-60/60+ |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `avg_revenue` | double | 平均营收 |  |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `avg_passengers` | double | 平均乘客数 |  |
| `share_pct` | double | 占比（%） |  |

## DWS · dws_zone_summary

- 存储路径：`data/dws/dws_zone_summary`
- 字段数：10　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `pu_location_id` | int32 | 上车区域 ID |  |
| `pu_zone` | string | 上车区域 |  |
| `pu_borough` | string | 上车行政区 |  |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `total_revenue` | double | 总营收 |  |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `airport_trip_count` | int64 | 机场行程量 |  |
| `demand_rank` | int32 | 需求排名 | 按行程量降序 |

## ADS · ads_borough_flow

- 存储路径：`data/ads/ads_borough_flow`
- 字段数：5　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `pu_borough` | string | 上车行政区 |  |
| `do_borough` | string | 下车行政区 |  |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |

## ADS · ads_daily_trend

- 存储路径：`data/ads/ads_daily_trend`
- 字段数：8　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `trip_date` | date32[day] | 日期 |  |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `total_revenue` | double | 总营收 |  |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `weekday_name` | string | 星期 |  |
| `is_weekend` | bool | 是否周末 | 布尔 |

## ADS · ads_demand_heatmap

- 存储路径：`data/ads/ads_demand_heatmap`
- 字段数：4　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `weekday_num` | int32 | 星期序号 |  |
| `weekday_name` | string | 星期 |  |
| `trip_hour` | int32 | 小时 |  |
| `trip_count` | int64 | 行程量 | 聚合计数 |

## ADS · ads_distance_distribution

- 存储路径：`data/ads/ads_distance_distribution`
- 字段数：4　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `distance_bucket` | string | 距离分桶 | 0-1/1-3/3-5/5-10/10-20/20+ |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `share_pct` | double | 占比（%） |  |
| `avg_revenue` | double | 平均营收 |  |

## ADS · ads_hourly_demand

- 存储路径：`data/ads/ads_hourly_demand`
- 字段数：7　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `trip_hour` | int32 | 小时 |  |
| `day_type` | string | 日类型 | 工作日/周末 |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `trip_share_pct` | double | 需求占比（%） |  |
| `avg_revenue` | double | 平均营收 |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `avg_speed` | double | 平均行程速度（mph） |  |

## ADS · ads_kpi_overview

- 存储路径：`data/ads/ads_kpi_overview`
- 字段数：13　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `total_trips` | int64 | 总出行次数 |  |
| `total_revenue` | double | 总营收 |  |
| `avg_revenue_per_trip` | double | 单均收入 |  |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `total_passengers` | int64 | 乘客总量 | sum(passenger_count) |
| `airport_trips` | int64 | 机场行程总量 |  |
| `airport_trip_pct` | double | 机场行程占比（%） |  |
| `tip_rate_pct` | double | 小费率（%） | 小费/营收 |
| `date_start` | date32[day] | 数据起始日期 |  |
| `date_end` | date32[day] | 数据结束日期 |  |
| `active_days` | int64 | 有数据天数 |  |

## ADS · ads_monthly_trend

- 存储路径：`data/ads/ads_monthly_trend`
- 字段数：11　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `month_label` | string | 月份标签 | YYYY-MM |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `total_revenue` | double | 总营收 |  |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `active_days` | int64 | 有数据天数 |  |
| `prev_trip_count` | int64 | prev_trip_count |  |
| `trip_mom_pct` | double | 行程量环比（%） |  |
| `prev_revenue` | double | prev_revenue |  |
| `revenue_mom_pct` | double | 营收环比（%） |  |

## ADS · ads_payment_mix

- 存储路径：`data/ads/ads_payment_mix`
- 字段数：8　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `payment_type` | int32 | 支付方式代码 |  |
| `payment_label` | string | 支付方式名称 | 中文映射 |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `total_revenue` | double | 总营收 |  |
| `tip_total` | double | 小费总额 |  |
| `revenue_share_pct` | double | 营收占比（%） |  |
| `tip_rate_pct` | double | 小费率（%） | 小费/营收 |
| `avg_fare` | double | 平均基础车费 |  |

## ADS · ads_peak_periods

- 存储路径：`data/ads/ads_peak_periods`
- 字段数：5　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `time_period` | string | 时段 |  |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `trip_share_pct` | double | 需求占比（%） |  |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `avg_revenue_per_trip` | double | 单均收入 |  |

## ADS · ads_top_routes

- 存储路径：`data/ads/ads_top_routes`
- 字段数：9　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `pu_zone` | string | 上车区域 |  |
| `pu_borough` | string | 上车行政区 |  |
| `do_zone` | string | 下车区域 |  |
| `do_borough` | string | 下车行政区 |  |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_revenue` | double | 平均营收 |  |
| `avg_speed` | double | 平均行程速度（mph） |  |

## ADS · ads_weekday_vs_weekend

- 存储路径：`data/ads/ads_weekday_vs_weekend`
- 字段数：9　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `day_type` | string | 日类型 | 工作日/周末 |
| `day_count` | int64 | 天数 |  |
| `avg_daily_trips` | double | 日均行程量 |  |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `avg_speed` | double | 平均行程速度（mph） |  |
| `avg_revenue_per_trip` | double | 单均收入 |  |
| `total_revenue` | double | 总营收 |  |
| `avg_passengers` | double | 平均乘客数 |  |

## ADS · ads_zone_ranking

- 存储路径：`data/ads/ads_zone_ranking`
- 字段数：9　分区数：0

| 字段 | 类型 | 含义 | 说明 |
|---|---|---|---|
| `demand_rank` | int32 | 需求排名 | 按行程量降序 |
| `pu_location_id` | int32 | 上车区域 ID |  |
| `pu_zone` | string | 上车区域 |  |
| `pu_borough` | string | 上车行政区 |  |
| `trip_count` | int64 | 行程量 | 聚合计数 |
| `total_revenue` | double | 总营收 |  |
| `avg_distance` | double | 平均行程距离（英里） |  |
| `avg_duration` | double | 平均行程时长（分钟） |  |
| `trip_share_pct` | double | 需求占比（%） |  |
