-- @id: A10
-- @name: 数据完整性检查
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 关键字段空值率检查，用于 DWD 层字段完整性质量监控。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT 'pickup_datetime' AS field_name,
       COUNT(*) AS total_rows,
       SUM(CASE WHEN pickup_datetime IS NULL THEN 1 ELSE 0 END) AS null_rows,
       ROUND(SUM(CASE WHEN pickup_datetime IS NULL THEN 1 ELSE 0 END) / COUNT(*) * 100, 4) AS null_pct
FROM dwd_trip_detail
UNION ALL
SELECT 'dropoff_datetime', COUNT(*), SUM(CASE WHEN dropoff_datetime IS NULL THEN 1 ELSE 0 END),
       ROUND(SUM(CASE WHEN dropoff_datetime IS NULL THEN 1 ELSE 0 END) / COUNT(*) * 100, 4)
FROM dwd_trip_detail
UNION ALL
SELECT 'pu_location_id', COUNT(*), SUM(CASE WHEN pu_location_id IS NULL THEN 1 ELSE 0 END),
       ROUND(SUM(CASE WHEN pu_location_id IS NULL THEN 1 ELSE 0 END) / COUNT(*) * 100, 4)
FROM dwd_trip_detail
UNION ALL
SELECT 'pu_zone', COUNT(*), SUM(CASE WHEN pu_zone IS NULL THEN 1 ELSE 0 END),
       ROUND(SUM(CASE WHEN pu_zone IS NULL THEN 1 ELSE 0 END) / COUNT(*) * 100, 4)
FROM dwd_trip_detail
UNION ALL
SELECT 'total_amount', COUNT(*), SUM(CASE WHEN total_amount IS NULL THEN 1 ELSE 0 END),
       ROUND(SUM(CASE WHEN total_amount IS NULL THEN 1 ELSE 0 END) / COUNT(*) * 100, 4)
FROM dwd_trip_detail
