-- ADS-01 平台核心指标总览（单行宽表）
-- 数据来源：dws_daily_summary（日汇总），速度用总里程/总时长加权还原
SELECT
    SUM(trip_count)                                                   AS total_trips,
    ROUND(SUM(total_revenue), 2)                                      AS total_revenue,
    ROUND(SUM(total_revenue) / SUM(trip_count), 2)                    AS avg_revenue_per_trip,
    ROUND(SUM(trip_count * avg_distance) / SUM(trip_count), 2)        AS avg_distance,
    ROUND(SUM(trip_count * avg_duration) / SUM(trip_count), 2)        AS avg_duration,
    ROUND(SUM(trip_count * avg_distance)
          / NULLIF(SUM(trip_count * avg_duration), 0) * 60, 2)        AS avg_speed,
    SUM(total_passengers)                                             AS total_passengers,
    SUM(airport_trip_count)                                           AS airport_trips,
    ROUND(SUM(airport_trip_count) / SUM(trip_count) * 100, 2)         AS airport_trip_pct,
    ROUND(SUM(tip_total) / NULLIF(SUM(total_revenue), 0) * 100, 2)    AS tip_rate_pct,
    MIN(pickup_date)                                                  AS date_start,
    MAX(pickup_date)                                                  AS date_end,
    COUNT(DISTINCT pickup_date)                                       AS active_days
FROM dws_daily_summary
