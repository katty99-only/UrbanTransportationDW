-- ADS-02 每日出行趋势（供看板折线图）
SELECT
    pickup_date                AS trip_date,
    trip_count,
    total_revenue,
    avg_distance,
    avg_duration,
    avg_speed,
    weekday_name,
    is_weekend
FROM dws_daily_summary
ORDER BY pickup_date
