-- @id: A25
-- @name: 乘客数分布
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 按乘客人数统计行程结构与占比，识别单人出行主导程度。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT passenger_count,
       COUNT(*)                                             AS trip_count,
       ROUND(COUNT(*) / SUM(COUNT(*)) OVER () * 100, 2)     AS share_pct,
       ROUND(AVG(total_amount), 2)                          AS avg_revenue,
       ROUND(AVG(trip_distance), 2)                         AS avg_distance
FROM dwd_trip_detail
GROUP BY passenger_count
ORDER BY passenger_count
