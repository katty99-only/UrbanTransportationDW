-- @id: A01
-- @name: 每日出行量统计
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 按自然日统计行程量与营收，反映整体业务规模与日间波动。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT pickup_date,
       COUNT(*)                          AS trip_count,
       ROUND(SUM(total_amount), 2)       AS total_revenue,
       ROUND(AVG(trip_distance), 2)      AS avg_distance,
       ROUND(AVG(duration_min), 2)       AS avg_duration
FROM dwd_trip_detail
GROUP BY pickup_date
ORDER BY pickup_date
