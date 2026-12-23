-- ADS-05 时段需求结构（凌晨/早高峰/日间平峰/晚高峰/夜间）
SELECT
    time_period,
    SUM(trip_count)                                                        AS trip_count,
    ROUND(SUM(trip_count) / SUM(SUM(trip_count)) OVER () * 100, 2)         AS trip_share_pct,
    ROUND(SUM(trip_count * avg_speed) / SUM(trip_count), 2)                AS avg_speed,
    ROUND(SUM(total_revenue) / SUM(trip_count), 2)                          AS avg_revenue_per_trip
FROM dws_time_period_summary
GROUP BY time_period
ORDER BY trip_count DESC
