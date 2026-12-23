-- @id: A05
-- @name: 长距离行程分析
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 筛选 10 英里以上长距离行程，按上车行政区比较里程与客单价。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT pu_borough,
       COUNT(*)                     AS long_trip_count,
       ROUND(AVG(trip_distance), 2) AS avg_distance,
       ROUND(AVG(total_amount), 2)  AS avg_revenue,
       ROUND(AVG(duration_min), 2)  AS avg_duration
FROM dwd_trip_detail
WHERE trip_distance >= 10
GROUP BY pu_borough
ORDER BY long_trip_count DESC
