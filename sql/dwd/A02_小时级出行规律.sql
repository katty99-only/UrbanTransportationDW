-- @id: A02
-- @name: 小时级出行规律
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 统计 24 小时分时需求与速度，识别城市昼夜出行节律。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT trip_hour,
       COUNT(*)                                AS trip_count,
       ROUND(AVG(total_amount), 2)             AS avg_revenue,
       ROUND(AVG(duration_min), 2)             AS avg_duration,
       ROUND(AVG(avg_speed_mph), 2)            AS avg_speed
FROM dwd_trip_detail
GROUP BY trip_hour
ORDER BY trip_hour
