-- @id: A14
-- @name: 周末与工作日对比
-- @layer: DWD
-- @source: dws_daily_summary
-- @desc: 按日汇总还原工作日与周末的单日平均需求、速度与客单价差异。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT CASE WHEN is_weekend THEN '周末' ELSE '工作日' END          AS day_type,
       COUNT(DISTINCT pickup_date)                                 AS day_count,
       ROUND(SUM(trip_count) / COUNT(DISTINCT pickup_date), 0)     AS avg_daily_trips,
       ROUND(SUM(trip_count * avg_speed) / SUM(trip_count), 2)     AS avg_speed,
       ROUND(SUM(total_revenue) / SUM(trip_count), 2)              AS avg_revenue_per_trip,
       ROUND(SUM(tip_total) / SUM(total_revenue) * 100, 2)         AS tip_rate_pct
FROM dws_daily_summary
GROUP BY is_weekend
ORDER BY day_type DESC
