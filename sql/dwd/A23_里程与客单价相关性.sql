-- @id: A23
-- @name: 里程与客单价相关性
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 计算行程距离与总金额的皮尔逊相关系数，验证计价逻辑合理性。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT COUNT(*)                          AS sample_rows,
       ROUND(CORR(trip_distance, total_amount), 4) AS corr_distance_amount,
       ROUND(CORR(duration_min, total_amount), 4)  AS corr_duration_amount,
       ROUND(AVG(total_amount / trip_distance), 4) AS avg_amount_per_mile
FROM dwd_trip_detail
WHERE trip_distance > 0
