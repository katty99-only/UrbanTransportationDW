-- @id: A03
-- @name: 平均行程距离分析
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 按月统计平均与中位行程距离，比较不同月份出行半径差异。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT data_month,
       COUNT(*)                                        AS trip_count,
       ROUND(AVG(trip_distance), 2)                    AS avg_distance,
       ROUND(PERCENTILE_APPROX(trip_distance, 0.5), 2) AS median_distance,
       ROUND(MAX(trip_distance), 2)                    AS max_distance
FROM dwd_trip_detail
GROUP BY data_month
ORDER BY data_month
