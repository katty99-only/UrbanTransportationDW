-- ADS-07 工作日与周末交通特征对比
WITH base AS (
    SELECT
        is_weekend,
        CASE WHEN is_weekend THEN '周末' ELSE '工作日' END AS day_type,
        COUNT(DISTINCT pickup_date)                        AS day_count,
        SUM(trip_count)                                    AS trips,
        SUM(total_revenue)                                 AS revenue,
        SUM(trip_count * avg_distance)                     AS distance_sum,
        SUM(trip_count * avg_duration)                     AS duration_sum,
        SUM(total_passengers)                              AS passengers
    FROM dws_daily_summary
    GROUP BY is_weekend
)
SELECT
    day_type,
    day_count,
    ROUND(trips / day_count, 0)                                        AS avg_daily_trips,
    ROUND(distance_sum / trips, 2)                                     AS avg_distance,
    ROUND(duration_sum / trips, 2)                                     AS avg_duration,
    ROUND(distance_sum / NULLIF(duration_sum, 0) * 60, 2)              AS avg_speed,
    ROUND(revenue / trips, 2)                                          AS avg_revenue_per_trip,
    ROUND(revenue, 2)                                                  AS total_revenue,
    ROUND(passengers / trips, 2)                                       AS avg_passengers
FROM base
ORDER BY day_type DESC
