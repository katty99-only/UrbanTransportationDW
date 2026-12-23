-- @id: A18
-- @name: 同比分析（YoY）
-- @layer: DWS
-- @source: dws_monthly_summary
-- @desc: 同月跨年对比。当前数据集仅覆盖 2024 年 1-3 月，缺少 2023 年同月数据，查询可执行但结果为空；扩月后自动生效。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT cur.month_label              AS current_month,
       prev.month_label             AS previous_year_month,
       cur.trip_count               AS current_trips,
       prev.trip_count              AS previous_trips,
       ROUND((cur.trip_count - prev.trip_count) / prev.trip_count * 100, 2) AS trip_yoy_pct
FROM dws_monthly_summary cur
JOIN dws_monthly_summary prev
  ON cur.trip_month = prev.trip_month
 AND prev.trip_year = cur.trip_year - 1
ORDER BY cur.month_label
