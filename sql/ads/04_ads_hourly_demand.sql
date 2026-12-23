-- ADS-04 小时级需求分布（按工作日/周末拆分，含占比）
SELECT
    trip_hour,
    day_type,
    trip_count,
    ROUND(trip_count / SUM(trip_count) OVER (PARTITION BY day_type) * 100, 2) AS trip_share_pct,
    avg_revenue,
    avg_duration,
    avg_speed
FROM dws_hourly_pattern
ORDER BY day_type, trip_hour
