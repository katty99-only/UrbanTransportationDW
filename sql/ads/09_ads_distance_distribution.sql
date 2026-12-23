-- ADS-09 行程距离分布（由距离×时长交叉汇总上卷）
SELECT
    distance_bucket,
    SUM(trip_count)                                        AS trip_count,
    ROUND(SUM(trip_count) / SUM(SUM(trip_count)) OVER () * 100, 2) AS share_pct,
    ROUND(SUM(trip_count * avg_revenue) / SUM(trip_count), 2)      AS avg_revenue
FROM dws_trip_characteristics
GROUP BY distance_bucket
ORDER BY trip_count DESC
