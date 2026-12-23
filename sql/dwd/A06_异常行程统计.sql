-- @id: A06
-- @name: 异常行程统计
-- @layer: DWD
-- @source: yellow_taxi_rejects
-- @desc: 隔离区异常数据按原因分类统计，占比以隔离区总量为分母。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT reject_reason,
       COUNT(*)                                                    AS reject_count,
       ROUND(COUNT(*) / SUM(COUNT(*)) OVER () * 100, 2)            AS share_pct,
       ROUND(AVG(trip_distance), 2)                                AS avg_distance,
       ROUND(AVG(total_amount), 2)                                 AS avg_amount
FROM yellow_taxi_rejects
GROUP BY reject_reason
ORDER BY reject_count DESC
