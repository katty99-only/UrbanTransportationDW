-- @id: A08
-- @name: 行程价格分布
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 按客单价分档统计行程结构与平均时长，观察价格带分布。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT CASE
           WHEN total_amount < 10 THEN '0-10 美元'
           WHEN total_amount < 20 THEN '10-20 美元'
           WHEN total_amount < 30 THEN '20-30 美元'
           WHEN total_amount < 50 THEN '30-50 美元'
           ELSE '50+ 美元'
       END                                                         AS price_band,
       COUNT(*)                                                    AS trip_count,
       ROUND(COUNT(*) / SUM(COUNT(*)) OVER () * 100, 2)            AS share_pct,
       ROUND(AVG(duration_min), 2)                                 AS avg_duration,
       ROUND(AVG(trip_distance), 2)                                AS avg_distance
FROM dwd_trip_detail
GROUP BY price_band
ORDER BY trip_count DESC
