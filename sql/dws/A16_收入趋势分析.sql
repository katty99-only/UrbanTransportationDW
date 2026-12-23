-- @id: A16
-- @name: 收入趋势分析
-- @layer: DWS
-- @source: dws_daily_summary
-- @desc: 日营收与 7 日移动平均，平滑周末波动观察收入走势。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT pickup_date,
       total_revenue,
       ROUND(AVG(total_revenue) OVER (ORDER BY pickup_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS revenue_ma7,
       ROUND(AVG(trip_count) OVER (ORDER BY pickup_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 0)    AS trips_ma7
FROM dws_daily_summary
ORDER BY pickup_date
