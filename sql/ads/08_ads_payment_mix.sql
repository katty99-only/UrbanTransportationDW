-- ADS-08 支付方式结构
SELECT
    payment_type,
    payment_label,
    trip_count,
    total_revenue,
    tip_total,
    ROUND(total_revenue / SUM(total_revenue) OVER () * 100, 2) AS revenue_share_pct,
    ROUND(tip_total / NULLIF(total_revenue, 0) * 100, 2)       AS tip_rate_pct,
    avg_fare
FROM dws_revenue_summary
ORDER BY total_revenue DESC
