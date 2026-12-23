-- ADS-11 热门 OD 线路（Top 25，按上车/下车区域组合）
SELECT
    pu_zone,
    pu_borough,
    do_zone,
    do_borough,
    COUNT(*)                          AS trip_count,
    ROUND(AVG(duration_min), 2)       AS avg_duration,
    ROUND(AVG(trip_distance), 2)      AS avg_distance,
    ROUND(AVG(total_amount), 2)       AS avg_revenue,
    ROUND(AVG(avg_speed_mph), 2)      AS avg_speed
FROM dwd_trip_detail
GROUP BY pu_zone, pu_borough, do_zone, do_borough
ORDER BY trip_count DESC
LIMIT 25
