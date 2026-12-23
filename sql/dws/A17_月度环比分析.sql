-- @id: A17
-- @name: 月度环比分析
-- @layer: DWS
-- @source: dws_monthly_summary
-- @desc: 月度行程量与营收的环比增长率（MoM）。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT month_label,
       trip_count,
       total_revenue,
       LAG(trip_count) OVER (ORDER BY month_label)    AS prev_trips,
       ROUND((trip_count - LAG(trip_count) OVER (ORDER BY month_label))
             / LAG(trip_count) OVER (ORDER BY month_label) * 100, 2) AS trip_mom_pct,
       LAG(total_revenue) OVER (ORDER BY month_label) AS prev_revenue,
       ROUND((total_revenue - LAG(total_revenue) OVER (ORDER BY month_label))
             / LAG(total_revenue) OVER (ORDER BY month_label) * 100, 2) AS revenue_mom_pct
FROM dws_monthly_summary
ORDER BY month_label
