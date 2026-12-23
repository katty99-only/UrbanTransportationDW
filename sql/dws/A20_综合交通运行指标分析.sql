-- @id: A20
-- @name: 综合交通运行指标分析
-- @layer: DWS
-- @source: dws_daily_summary
-- @desc: 按日构建综合运行指标：需求量、营收、平均速度、机场占比、单均收入。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT pickup_date,
       trip_count,
       ROUND(total_revenue, 2)                                 AS total_revenue,
       ROUND(avg_speed, 2)                                     AS avg_speed,
       airport_trip_count,
       ROUND(airport_trip_count / trip_count * 100, 2)         AS airport_pct,
       ROUND(total_revenue / trip_count, 2)                    AS revenue_per_trip,
       weekday_name,
       is_weekend
FROM dws_daily_summary
ORDER BY pickup_date
