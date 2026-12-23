-- @id: A11
-- @name: 支付方式与消费行为
-- @layer: DWD
-- @source: dws_revenue_summary
-- @desc: 不同支付方式的行程量、营收占比、小费比例对比。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT payment_label,
       trip_count,
       total_revenue,
       revenue_share_pct,
       ROUND(tip_total, 2)  AS tip_total,
       ROUND(avg_tip_ratio * 100, 2) AS tip_ratio_pct,
       avg_fare
FROM dws_revenue_summary
ORDER BY total_revenue DESC
