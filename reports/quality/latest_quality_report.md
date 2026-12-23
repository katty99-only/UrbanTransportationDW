# 数据质量报告

- 运行编号：qc_20261223_234225
- 生成时间：2026-12-23T23:42:54
- 检查项：22，通过 22，失败 0，通过率 100.0%

| 检查项 | 数据层 | 数据表 | 实测值 | 阈值 | 结果 | 说明 |
|---|---|---|---|---|---|---|
| ODS 总行数 | ODS | ods_yellow_taxi_trips | 9554778.0 | >0 | 通过 | 9554778 行 |
| 隔离区行数 | DWD | yellow_taxi_rejects | 370112.0 | >=0 | 通过 | 370112 行 |
| 数据类型正确性 | DWD | dwd_trip_detail | 0.0 | 不匹配字段=0 | 通过 | 全部匹配 |
| DWD 总行数 | DWD | dwd_trip_detail | 9184665.0 | >0 | 通过 | 9184665 行 |
| 字段完整性:trip_id | DWD | dwd_trip_detail | 0.0 | <= 0.0 | 通过 | 空值 0/9184665 |
| 字段完整性:pickup_datetime | DWD | dwd_trip_detail | 0.0 | <= 0.0 | 通过 | 空值 0/9184665 |
| 字段完整性:dropoff_datetime | DWD | dwd_trip_detail | 0.0 | <= 0.0 | 通过 | 空值 0/9184665 |
| 字段完整性:pu_zone | DWD | dwd_trip_detail | 0.0 | <= 0.02 | 通过 | 空值 0/9184665 |
| 字段完整性:total_amount | DWD | dwd_trip_detail | 0.0 | <= 0.0 | 通过 | 空值 0/9184665 |
| 数值合理性:duration_min | DWD | dwd_trip_detail | 0.0 | [0.5,1440.0]分钟 | 通过 | 越界 0 行 |
| 数值合理性:trip_distance | DWD | dwd_trip_detail | 0.0 | [0.1,100.0]英里 | 通过 | 越界 0 行 |
| 数值合理性:total_amount | DWD | dwd_trip_detail | 0.0 | [0.0,1000.0]美元 | 通过 | 越界 0 行 |
| 数值合理性:passenger_count | DWD | dwd_trip_detail | 0.0 | [0,6]人 | 通过 | 越界 0 行 |
| 时间范围:pickup_datetime | DWD | dwd_trip_detail | 0.0 | 空值=0 | 通过 | 时间范围 2024-01-01 00:00:00 ~ 2024-03-31 23:59:59 |
| 业务唯一性:trip_id | DWD | dwd_trip_detail | 0.0 | 重复=0 | 通过 | 重复 0 行 |
| 数据重复率 | DWD | dwd_trip_detail | 0.0 | <= 0.01% | 通过 | 0/9184665 |
| 分层一致性:DWS日汇总 vs DWD | DWS | dws_daily_summary | 0.0 | 差额=0 | 通过 | DWD=9184665, DWS日汇总=9184665 |
| 分层一致性:DWS月汇总 vs DWD | DWS | dws_monthly_summary | 0.0 | 差额=0 | 通过 | DWD=9184665, DWS月汇总=9184665 |
| 分层一致性:区域汇总覆盖率 | DWS | dws_zone_summary | 0.0 | <= 0.1% | 通过 | DWD=9184665, 区域汇总=9184665, 差额=0 |
| ADS 总出行次数 vs DWD | ADS | ads_kpi_overview | 0.0 | 差额=0 | 通过 | DWD=9184665, ADS=9184665 |
| ADS 数据完整性 | ADS | ads_* | 0.0 | 空表=0 | 通过 | 检查 11 张表，空表: [] |
| 数量守恒:ODS=DWD+隔离区+重复 | ALL | ods/dwd | 0.0 | 差额=0 | 通过 | ODS=9554778, DWD=9184665, 隔离=370112, 重复=1 |