-- ADS-03 月度出行趋势与环比（LAG 窗口函数计算 MoM 增长率）
SELECT
    month_label,
    trip_count,
    total_revenue,
    avg_distance,
    avg_duration,
    avg_speed,
    active_days,
    LAG(trip_count) OVER (ORDER BY month_label)        AS prev_trip_count,
    ROUND((trip_count - LAG(trip_count) OVER (ORDER BY month_label))
          / LAG(trip_count) OVER (ORDER BY month_label) * 100, 2) AS trip_mom_pct,
    LAG(total_revenue) OVER (ORDER BY month_label)     AS prev_revenue,
    ROUND((total_revenue - LAG(total_revenue) OVER (ORDER BY month_label))
          / LAG(total_revenue) OVER (ORDER BY month_label) * 100, 2) AS revenue_mom_pct
FROM dws_monthly_summary
ORDER BY month_label
