-- @id: A04
-- @name: 平均行程时间分析
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 按时段统计平均行程时长与平均速度，量化各时段通行效率。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT time_period,
       COUNT(*)                        AS trip_count,
       ROUND(AVG(duration_min), 2)     AS avg_duration,
       ROUND(AVG(avg_speed_mph), 2)    AS avg_speed,
       ROUND(PERCENTILE_APPROX(duration_min, 0.9), 2) AS p90_duration
FROM dwd_trip_detail
GROUP BY time_period
ORDER BY trip_count DESC
