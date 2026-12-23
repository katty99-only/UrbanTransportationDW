-- @id: A24
-- @name: 拥堵指数分析
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 按小时平均速度划分拥堵等级，统计各等级行程占比，近似量化路网拥堵。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT trip_hour,
       COUNT(*)                            AS trip_count,
       ROUND(AVG(avg_speed_mph), 2)        AS avg_speed,
       CASE
           WHEN AVG(avg_speed_mph) < 8  THEN '严重拥堵'
           WHEN AVG(avg_speed_mph) < 12 THEN '拥堵'
           WHEN AVG(avg_speed_mph) < 20 THEN '缓行'
           ELSE '畅通'
       END                                 AS congestion_level
FROM dwd_trip_detail
GROUP BY trip_hour
ORDER BY trip_hour
