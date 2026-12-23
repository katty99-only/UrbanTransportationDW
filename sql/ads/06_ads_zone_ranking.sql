-- ADS-06 上车区域需求排名（Top 30）
SELECT
    demand_rank,
    pu_location_id,
    pu_zone,
    pu_borough,
    trip_count,
    total_revenue,
    avg_distance,
    avg_duration,
    ROUND(trip_count / SUM(trip_count) OVER () * 100, 2) AS trip_share_pct
FROM dws_zone_summary
WHERE demand_rank <= 30
ORDER BY demand_rank
