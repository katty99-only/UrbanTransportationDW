-- @id: A12
-- @name: 机场行程分析
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 对比机场类行程（JFK/LGA/EWR）与普通行程的里程、时长与客单价。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT is_airport_trip,
       COUNT(*)                     AS trip_count,
       ROUND(AVG(trip_distance), 2) AS avg_distance,
       ROUND(AVG(duration_min), 2)  AS avg_duration,
       ROUND(AVG(total_amount), 2)  AS avg_revenue,
       ROUND(AVG(avg_speed_mph), 2) AS avg_speed
FROM dwd_trip_detail
GROUP BY is_airport_trip
ORDER BY trip_count DESC
