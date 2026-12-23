# SQL 分析中心目录

生成时间：2026-12-23 23:42　执行引擎：Spark SQL (4.0.5, local[4])

| 编号 | 查询名称 | 数据层 | 数据来源 | 结果行数 | 耗时(s) | 状态 | 业务含义 |
|---|---|---|---|---|---|---|---|
| A01 | 每日出行量统计 | DWD | dwd_trip_detail | 91 | 4.38 | success | 按自然日统计行程量与营收，反映整体业务规模与日间波动。 |
| A02 | 小时级出行规律 | DWD | dwd_trip_detail | 24 | 1.6 | success | 统计 24 小时分时需求与速度，识别城市昼夜出行节律。 |
| A03 | 平均行程距离分析 | DWD | dwd_trip_detail | 3 | 4.51 | success | 按月统计平均与中位行程距离，比较不同月份出行半径差异。 |
| A04 | 平均行程时间分析 | DWD | dwd_trip_detail | 5 | 4.66 | success | 按时段统计平均行程时长与平均速度，量化各时段通行效率。 |
| A05 | 长距离行程分析 | DWD | dwd_trip_detail | 8 | 1.78 | success | 筛选 10 英里以上长距离行程，按上车行政区比较里程与客单价。 |
| A06 | 异常行程统计 | DWD | yellow_taxi_rejects | 6 | 0.86 | success | 隔离区异常数据按原因分类统计，占比以隔离区总量为分母。 |
| A07 | 重复数据统计 | DWD | dwd_trip_detail | 1 | 8.88 | success | 校验明细层业务主键唯一性，重复行数应为 0。 |
| A08 | 行程价格分布 | DWD | dwd_trip_detail | 5 | 1.58 | success | 按客单价分档统计行程结构与平均时长，观察价格带分布。 |
| A09 | 不同时段出行特征 | DWD | dws_time_period_summary | 5 | 0.43 | success | 工作日/周末 × 时段的需求量、速度与客单价交叉对比。 |
| A10 | 数据完整性检查 | DWD | dwd_trip_detail | 5 | 2.39 | success | 关键字段空值率检查，用于 DWD 层字段完整性质量监控。 |
| A11 | 支付方式与消费行为 | DWD | dws_revenue_summary | 5 | 0.3 | success | 不同支付方式的行程量、营收占比、小费比例对比。 |
| A12 | 机场行程分析 | DWD | dwd_trip_detail | 2 | 1.16 | success | 对比机场类行程（JFK/LGA/EWR）与普通行程的里程、时长与客单价。 |
| A13 | 区域需求变化 | DWD | dwd_trip_detail | 24 | 1.46 | success | 按月份与行政区统计需求，观察各区需求随月份的变化趋势。 |
| A14 | 周末与工作日对比 | DWD | dws_daily_summary | 2 | 0.59 | success | 按日汇总还原工作日与周末的单日平均需求、速度与客单价差异。 |
| A22 | 热门 OD 线路分析 | DWD | dwd_trip_detail | 20 | 3.26 | success | 上车区 × 下车区组合的 Top 20 热门线路及平均时长与客单价。 |
| A23 | 里程与客单价相关性 | DWD | dwd_trip_detail | 1 | 0.7 | success | 计算行程距离与总金额的皮尔逊相关系数，验证计价逻辑合理性。 |
| A24 | 拥堵指数分析 | DWD | dwd_trip_detail | 24 | 1.03 | success | 按小时平均速度划分拥堵等级，统计各等级行程占比，近似量化路网拥堵。 |
| A25 | 乘客数分布 | DWD | dwd_trip_detail | 8 | 0.92 | success | 按乘客人数统计行程结构与占比，识别单人出行主导程度。 |
| A15 | 高峰时段分析 | DWS | dws_hourly_pattern | 10 | 0.73 | success | 分别找出工作日与周末需求量最高的 5 个小时（窗口排名）。 |
| A16 | 收入趋势分析 | DWS | dws_daily_summary | 91 | 0.2 | success | 日营收与 7 日移动平均，平滑周末波动观察收入走势。 |
| A17 | 月度环比分析 | DWS | dws_monthly_summary | 3 | 0.22 | success | 月度行程量与营收的环比增长率（MoM）。 |
| A18 | 同比分析（YoY） | DWS | dws_monthly_summary | 0 | 0.28 | success | 同月跨年对比。当前数据集仅覆盖 2024 年 1-3 月，缺少 2023 年同月数据，查询可执行但结果为空；扩月后自动生效。 |
| A19 | 区域收入排名 | DWS | dws_zone_summary | 15 | 0.17 | success | 按上车区域营收排名 Top 15，识别高价值需求区。 |
| A20 | 综合交通运行指标分析 | DWS | dws_daily_summary | 91 | 0.26 | success | 按日构建综合运行指标：需求量、营收、平均速度、机场占比、单均收入。 |
| A21 | 数据分层一致性检查 | DWS | ods / dwd / quarantine | 3 | 0.73 | success | 校验 ODS = DWD + 隔离区 + 去重剔除 的数量守恒关系。 |

共 25 条查询，成功 25 条，总耗时 43.1 秒。