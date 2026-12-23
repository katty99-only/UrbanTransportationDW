-- @id: A15
-- @name: 高峰时段分析
-- @layer: DWS
-- @source: dws_hourly_pattern
-- @desc: 分别找出工作日与周末需求量最高的 5 个小时（窗口排名）。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

WITH hourly AS (
    SELECT day_type, trip_hour, SUM(trip_count) AS trip_count,
           ROUND(SUM(trip_count * avg_speed) / SUM(trip_count), 2) AS avg_speed
    FROM dws_hourly_pattern
    GROUP BY day_type, trip_hour
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY day_type ORDER BY trip_count DESC) AS rk
    FROM hourly
)
SELECT day_type, rk AS rank_no, trip_hour, trip_count, avg_speed
FROM ranked
WHERE rk <= 5
ORDER BY day_type DESC, rk
