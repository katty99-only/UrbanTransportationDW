-- @id: A22
-- @name: 热门 OD 线路分析
-- @layer: DWD
-- @source: dwd_trip_detail
-- @desc: 上车区 × 下车区组合的 Top 20 热门线路及平均时长与客单价。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT pu_zone, do_zone, pu_borough,
       COUNT(*)                     AS trip_count,
       ROUND(AVG(duration_min), 2)  AS avg_duration,
       ROUND(AVG(total_amount), 2)  AS avg_revenue,
       ROUND(AVG(avg_speed_mph), 2) AS avg_speed
FROM dwd_trip_detail
WHERE pu_zone IS NOT NULL AND do_zone IS NOT NULL
GROUP BY pu_zone, do_zone, pu_borough
ORDER BY trip_count DESC
LIMIT 20
