-- ADS-10 周 × 小时需求热力图（数据来源 DWD 明细，直接由明细聚合成应用层）
SELECT
    weekday_num,
    weekday_name,
    trip_hour,
    COUNT(*) AS trip_count
FROM dwd_trip_detail
GROUP BY weekday_num, weekday_name, trip_hour
ORDER BY weekday_num, trip_hour
