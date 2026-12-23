-- @id: A07
-- @name: 重复数据统计
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 校验明细层业务主键唯一性，重复行数应为 0。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT COUNT(*)                                AS total_rows,
       COUNT(DISTINCT trip_id)                 AS distinct_trip_id,
       COUNT(*) - COUNT(DISTINCT trip_id)      AS duplicate_rows,
       ROUND((COUNT(*) - COUNT(DISTINCT trip_id)) / COUNT(*) * 100, 4) AS duplicate_rate_pct
FROM dwd_trip_detail
