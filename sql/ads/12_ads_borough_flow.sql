-- ADS-12 行政区之间出行流向矩阵（Borough × Borough）
SELECT
    pu_borough,
    do_borough,
    COUNT(*)                     AS trip_count,
    ROUND(AVG(trip_distance), 2) AS avg_distance,
    ROUND(AVG(duration_min), 2)  AS avg_duration
FROM dwd_trip_detail
WHERE pu_borough IS NOT NULL AND do_borough IS NOT NULL
GROUP BY pu_borough, do_borough
ORDER BY trip_count DESC
