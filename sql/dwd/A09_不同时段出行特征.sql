-- @id: A09
-- @name: 不同时段出行特征
-- @layer: DWD
-- @source: dws_time_period_summary
-- @desc: 工作日/周末 × 时段的需求量、速度与客单价交叉对比。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT time_period,
       SUM(CASE WHEN day_type = '工作日' THEN trip_count ELSE 0 END) AS weekday_trips,
       SUM(CASE WHEN day_type = '周末'   THEN trip_count ELSE 0 END) AS weekend_trips,
       ROUND(MAX(CASE WHEN day_type = '工作日' THEN avg_speed END), 2) AS weekday_speed,
       ROUND(MAX(CASE WHEN day_type = '周末'   THEN avg_speed END), 2) AS weekend_speed,
       ROUND(MAX(CASE WHEN day_type = '工作日' THEN avg_revenue END), 2) AS weekday_avg_revenue
FROM dws_time_period_summary
GROUP BY time_period
ORDER BY weekday_trips DESC
