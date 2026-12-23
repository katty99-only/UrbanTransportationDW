-- @id: A19
-- @name: 区域收入排名
-- @layer: DWS
-- @source: dws_zone_summary
-- @desc: 按上车区域营收排名 Top 15，识别高价值需求区。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT demand_rank,
       pu_zone,
       pu_borough,
       trip_count,
       total_revenue,
       ROUND(total_revenue / SUM(total_revenue) OVER () * 100, 2) AS revenue_share_pct,
       ROUND(total_revenue / trip_count, 2)                       AS avg_revenue_per_trip
FROM dws_zone_summary
WHERE demand_rank <= 15
ORDER BY demand_rank
