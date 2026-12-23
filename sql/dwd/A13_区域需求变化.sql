-- @id: A13
-- @name: 区域需求变化
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 按月份与行政区统计需求，观察各区需求随月份的变化趋势。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT data_month,
       pu_borough,
       COUNT(*)                    AS trip_count,
       ROUND(AVG(total_amount), 2) AS avg_revenue
FROM dwd_trip_detail
WHERE pu_borough IS NOT NULL
GROUP BY data_month, pu_borough
ORDER BY data_month, trip_count DESC
