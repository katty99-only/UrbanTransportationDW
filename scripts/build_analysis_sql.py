"""生成 SQL 分析中心的 25 条业务查询文件（幂等，仅在文件缺失时写入）。

每个文件头部包含元数据（@id / @name / @layer / @source / @desc），
供 scripts/run_sql.py 解析并在 Spark SQL 中真实执行。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

QUERIES: dict[str, dict] = {
    # ---------------------------------------------------------------- DWD 明细层
    "A01": {
        "layer": "dwd",
        "name": "每日出行量统计",
        "source": "dwd_trip_detail",
        "desc": "按自然日统计行程量与营收，反映整体业务规模与日间波动。",
        "sql": """
SELECT pickup_date,
       COUNT(*)                          AS trip_count,
       ROUND(SUM(total_amount), 2)       AS total_revenue,
       ROUND(AVG(trip_distance), 2)      AS avg_distance,
       ROUND(AVG(duration_min), 2)       AS avg_duration
FROM dwd_trip_detail
GROUP BY pickup_date
ORDER BY pickup_date
""",
    },
    "A02": {
        "layer": "dwd",
        "name": "小时级出行规律",
        "source": "dwd_trip_detail",
        "desc": "统计 24 小时分时需求与速度，识别城市昼夜出行节律。",
        "sql": """
SELECT trip_hour,
       COUNT(*)                                AS trip_count,
       ROUND(AVG(total_amount), 2)             AS avg_revenue,
       ROUND(AVG(duration_min), 2)             AS avg_duration,
       ROUND(AVG(avg_speed_mph), 2)            AS avg_speed
FROM dwd_trip_detail
GROUP BY trip_hour
ORDER BY trip_hour
""",
    },
    "A03": {
        "layer": "dwd",
        "name": "平均行程距离分析",
        "source": "dwd_trip_detail",
        "desc": "按月统计平均与中位行程距离，比较不同月份出行半径差异。",
        "sql": """
SELECT data_month,
       COUNT(*)                                        AS trip_count,
       ROUND(AVG(trip_distance), 2)                    AS avg_distance,
       ROUND(PERCENTILE_APPROX(trip_distance, 0.5), 2) AS median_distance,
       ROUND(MAX(trip_distance), 2)                    AS max_distance
FROM dwd_trip_detail
GROUP BY data_month
ORDER BY data_month
""",
    },
    "A04": {
        "layer": "dwd",
        "name": "平均行程时间分析",
        "source": "dwd_trip_detail",
        "desc": "按时段统计平均行程时长与平均速度，量化各时段通行效率。",
        "sql": """
SELECT time_period,
       COUNT(*)                        AS trip_count,
       ROUND(AVG(duration_min), 2)     AS avg_duration,
       ROUND(AVG(avg_speed_mph), 2)    AS avg_speed,
       ROUND(PERCENTILE_APPROX(duration_min, 0.9), 2) AS p90_duration
FROM dwd_trip_detail
GROUP BY time_period
ORDER BY trip_count DESC
""",
    },
    "A05": {
        "layer": "dwd",
        "name": "长距离行程分析",
        "source": "dwd_trip_detail",
        "desc": "筛选 10 英里以上长距离行程，按上车行政区比较里程与客单价。",
        "sql": """
SELECT pu_borough,
       COUNT(*)                     AS long_trip_count,
       ROUND(AVG(trip_distance), 2) AS avg_distance,
       ROUND(AVG(total_amount), 2)  AS avg_revenue,
       ROUND(AVG(duration_min), 2)  AS avg_duration
FROM dwd_trip_detail
WHERE trip_distance >= 10
GROUP BY pu_borough
ORDER BY long_trip_count DESC
""",
    },
    "A06": {
        "layer": "dwd",
        "name": "异常行程统计",
        "source": "yellow_taxi_rejects",
        "desc": "隔离区异常数据按原因分类统计，占比以隔离区总量为分母。",
        "sql": """
SELECT reject_reason,
       COUNT(*)                                                    AS reject_count,
       ROUND(COUNT(*) / SUM(COUNT(*)) OVER () * 100, 2)            AS share_pct,
       ROUND(AVG(trip_distance), 2)                                AS avg_distance,
       ROUND(AVG(total_amount), 2)                                 AS avg_amount
FROM yellow_taxi_rejects
GROUP BY reject_reason
ORDER BY reject_count DESC
""",
    },
    "A07": {
        "layer": "dwd",
        "name": "重复数据统计",
        "source": "dwd_trip_detail",
        "desc": "校验明细层业务主键唯一性，重复行数应为 0。",
        "sql": """
SELECT COUNT(*)                                AS total_rows,
       COUNT(DISTINCT trip_id)                 AS distinct_trip_id,
       COUNT(*) - COUNT(DISTINCT trip_id)      AS duplicate_rows,
       ROUND((COUNT(*) - COUNT(DISTINCT trip_id)) / COUNT(*) * 100, 4) AS duplicate_rate_pct
FROM dwd_trip_detail
""",
    },
    "A08": {
        "layer": "dwd",
        "name": "行程价格分布",
        "source": "dwd_trip_detail",
        "desc": "按客单价分档统计行程结构与平均时长，观察价格带分布。",
        "sql": """
SELECT CASE
           WHEN total_amount < 10 THEN '0-10 美元'
           WHEN total_amount < 20 THEN '10-20 美元'
           WHEN total_amount < 30 THEN '20-30 美元'
           WHEN total_amount < 50 THEN '30-50 美元'
           ELSE '50+ 美元'
       END                                                         AS price_band,
       COUNT(*)                                                    AS trip_count,
       ROUND(COUNT(*) / SUM(COUNT(*)) OVER () * 100, 2)            AS share_pct,
       ROUND(AVG(duration_min), 2)                                 AS avg_duration,
       ROUND(AVG(trip_distance), 2)                                AS avg_distance
FROM dwd_trip_detail
GROUP BY price_band
ORDER BY trip_count DESC
""",
    },
    "A09": {
        "layer": "dwd",
        "name": "不同时段出行特征",
        "source": "dws_time_period_summary",
        "desc": "工作日/周末 × 时段的需求量、速度与客单价交叉对比。",
        "sql": """
SELECT time_period,
       SUM(CASE WHEN day_type = '工作日' THEN trip_count ELSE 0 END) AS weekday_trips,
       SUM(CASE WHEN day_type = '周末'   THEN trip_count ELSE 0 END) AS weekend_trips,
       ROUND(MAX(CASE WHEN day_type = '工作日' THEN avg_speed END), 2) AS weekday_speed,
       ROUND(MAX(CASE WHEN day_type = '周末'   THEN avg_speed END), 2) AS weekend_speed,
       ROUND(MAX(CASE WHEN day_type = '工作日' THEN avg_revenue END), 2) AS weekday_avg_revenue
FROM dws_time_period_summary
GROUP BY time_period
ORDER BY weekday_trips DESC
""",
    },
    "A10": {
        "layer": "dwd",
        "name": "数据完整性检查",
        "source": "dwd_trip_detail",
        "desc": "关键字段空值率检查，用于 DWD 层字段完整性质量监控。",
        "sql": """
SELECT 'pickup_datetime' AS field_name,
       COUNT(*) AS total_rows,
       SUM(CASE WHEN pickup_datetime IS NULL THEN 1 ELSE 0 END) AS null_rows,
       ROUND(SUM(CASE WHEN pickup_datetime IS NULL THEN 1 ELSE 0 END) / COUNT(*) * 100, 4) AS null_pct
FROM dwd_trip_detail
UNION ALL
SELECT 'dropoff_datetime', COUNT(*), SUM(CASE WHEN dropoff_datetime IS NULL THEN 1 ELSE 0 END),
       ROUND(SUM(CASE WHEN dropoff_datetime IS NULL THEN 1 ELSE 0 END) / COUNT(*) * 100, 4)
FROM dwd_trip_detail
UNION ALL
SELECT 'pu_location_id', COUNT(*), SUM(CASE WHEN pu_location_id IS NULL THEN 1 ELSE 0 END),
       ROUND(SUM(CASE WHEN pu_location_id IS NULL THEN 1 ELSE 0 END) / COUNT(*) * 100, 4)
FROM dwd_trip_detail
UNION ALL
SELECT 'pu_zone', COUNT(*), SUM(CASE WHEN pu_zone IS NULL THEN 1 ELSE 0 END),
       ROUND(SUM(CASE WHEN pu_zone IS NULL THEN 1 ELSE 0 END) / COUNT(*) * 100, 4)
FROM dwd_trip_detail
UNION ALL
SELECT 'total_amount', COUNT(*), SUM(CASE WHEN total_amount IS NULL THEN 1 ELSE 0 END),
       ROUND(SUM(CASE WHEN total_amount IS NULL THEN 1 ELSE 0 END) / COUNT(*) * 100, 4)
FROM dwd_trip_detail
""",
    },
    "A11": {
        "layer": "dwd",
        "name": "支付方式与消费行为",
        "source": "dws_revenue_summary",
        "desc": "不同支付方式的行程量、营收占比、小费比例对比。",
        "sql": """
SELECT payment_label,
       trip_count,
       total_revenue,
       revenue_share_pct,
       ROUND(tip_total, 2)  AS tip_total,
       ROUND(avg_tip_ratio * 100, 2) AS tip_ratio_pct,
       avg_fare
FROM dws_revenue_summary
ORDER BY total_revenue DESC
""",
    },
    "A12": {
        "layer": "dwd",
        "name": "机场行程分析",
        "source": "dwd_trip_detail",
        "desc": "对比机场类行程（JFK/LGA/EWR）与普通行程的里程、时长与客单价。",
        "sql": """
SELECT is_airport_trip,
       COUNT(*)                     AS trip_count,
       ROUND(AVG(trip_distance), 2) AS avg_distance,
       ROUND(AVG(duration_min), 2)  AS avg_duration,
       ROUND(AVG(total_amount), 2)  AS avg_revenue,
       ROUND(AVG(avg_speed_mph), 2) AS avg_speed
FROM dwd_trip_detail
GROUP BY is_airport_trip
ORDER BY trip_count DESC
""",
    },
    "A13": {
        "layer": "dwd",
        "name": "区域需求变化",
        "source": "dwd_trip_detail",
        "desc": "按月份与行政区统计需求，观察各区需求随月份的变化趋势。",
        "sql": """
SELECT data_month,
       pu_borough,
       COUNT(*)                    AS trip_count,
       ROUND(AVG(total_amount), 2) AS avg_revenue
FROM dwd_trip_detail
WHERE pu_borough IS NOT NULL
GROUP BY data_month, pu_borough
ORDER BY data_month, trip_count DESC
""",
    },
    "A14": {
        "layer": "dwd",
        "name": "周末与工作日对比",
        "source": "dws_daily_summary",
        "desc": "按日汇总还原工作日与周末的单日平均需求、速度与客单价差异。",
        "sql": """
SELECT CASE WHEN is_weekend THEN '周末' ELSE '工作日' END          AS day_type,
       COUNT(DISTINCT pickup_date)                                 AS day_count,
       ROUND(SUM(trip_count) / COUNT(DISTINCT pickup_date), 0)     AS avg_daily_trips,
       ROUND(SUM(trip_count * avg_speed) / SUM(trip_count), 2)     AS avg_speed,
       ROUND(SUM(total_revenue) / SUM(trip_count), 2)              AS avg_revenue_per_trip,
       ROUND(SUM(tip_total) / SUM(total_revenue) * 100, 2)         AS tip_rate_pct
FROM dws_daily_summary
GROUP BY is_weekend
ORDER BY day_type DESC
""",
    },
    # ---------------------------------------------------------------- DWS 汇总层
    "A15": {
        "layer": "dws",
        "name": "高峰时段分析",
        "source": "dws_hourly_pattern",
        "desc": "分别找出工作日与周末需求量最高的 5 个小时（窗口排名）。",
        "sql": """
WITH hourly AS (
    SELECT day_type, trip_hour, SUM(trip_count) AS trip_count,
           ROUND(SUM(trip_count * avg_speed) / SUM(trip_count), 2) AS avg_speed
    FROM dws_hourly_pattern
    GROUP BY day_type, trip_hour
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY day_type ORDER BY trip_count DESC) AS rk
    FROM hourly
)
SELECT day_type, rk AS rank_no, trip_hour, trip_count, avg_speed
FROM ranked
WHERE rk <= 5
ORDER BY day_type DESC, rk
""",
    },
    "A16": {
        "layer": "dws",
        "name": "收入趋势分析",
        "source": "dws_daily_summary",
        "desc": "日营收与 7 日移动平均，平滑周末波动观察收入走势。",
        "sql": """
SELECT pickup_date,
       total_revenue,
       ROUND(AVG(total_revenue) OVER (ORDER BY pickup_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS revenue_ma7,
       ROUND(AVG(trip_count) OVER (ORDER BY pickup_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 0)    AS trips_ma7
FROM dws_daily_summary
ORDER BY pickup_date
""",
    },
    "A17": {
        "layer": "dws",
        "name": "月度环比分析",
        "source": "dws_monthly_summary",
        "desc": "月度行程量与营收的环比增长率（MoM）。",
        "sql": """
SELECT month_label,
       trip_count,
       total_revenue,
       LAG(trip_count) OVER (ORDER BY month_label)    AS prev_trips,
       ROUND((trip_count - LAG(trip_count) OVER (ORDER BY month_label))
             / LAG(trip_count) OVER (ORDER BY month_label) * 100, 2) AS trip_mom_pct,
       LAG(total_revenue) OVER (ORDER BY month_label) AS prev_revenue,
       ROUND((total_revenue - LAG(total_revenue) OVER (ORDER BY month_label))
             / LAG(total_revenue) OVER (ORDER BY month_label) * 100, 2) AS revenue_mom_pct
FROM dws_monthly_summary
ORDER BY month_label
""",
    },
    "A18": {
        "layer": "dws",
        "name": "同比分析（YoY）",
        "source": "dws_monthly_summary",
        "desc": "同月跨年对比。当前数据集仅覆盖 2024 年 1-3 月，缺少 2023 年同月数据，查询可执行但结果为空；扩月后自动生效。",
        "sql": """
SELECT cur.month_label              AS current_month,
       prev.month_label             AS previous_year_month,
       cur.trip_count               AS current_trips,
       prev.trip_count              AS previous_trips,
       ROUND((cur.trip_count - prev.trip_count) / prev.trip_count * 100, 2) AS trip_yoy_pct
FROM dws_monthly_summary cur
JOIN dws_monthly_summary prev
  ON cur.trip_month = prev.trip_month
 AND prev.trip_year = cur.trip_year - 1
ORDER BY cur.month_label
""",
    },
    "A19": {
        "layer": "dws",
        "name": "区域收入排名",
        "source": "dws_zone_summary",
        "desc": "按上车区域营收排名 Top 15，识别高价值需求区。",
        "sql": """
SELECT demand_rank,
       pu_zone,
       pu_borough,
       trip_count,
       total_revenue,
       ROUND(total_revenue / SUM(total_revenue) OVER () * 100, 2) AS revenue_share_pct,
       ROUND(total_revenue / trip_count, 2)                       AS avg_revenue_per_trip
FROM dws_zone_summary
WHERE demand_rank <= 15
ORDER BY demand_rank
""",
    },
    "A20": {
        "layer": "dws",
        "name": "综合交通运行指标分析",
        "source": "dws_daily_summary",
        "desc": "按日构建综合运行指标：需求量、营收、平均速度、机场占比、单均收入。",
        "sql": """
SELECT pickup_date,
       trip_count,
       ROUND(total_revenue, 2)                                 AS total_revenue,
       ROUND(avg_speed, 2)                                     AS avg_speed,
       airport_trip_count,
       ROUND(airport_trip_count / trip_count * 100, 2)         AS airport_pct,
       ROUND(total_revenue / trip_count, 2)                    AS revenue_per_trip,
       weekday_name,
       is_weekend
FROM dws_daily_summary
ORDER BY pickup_date
""",
    },
    "A21": {
        "layer": "dws",
        "name": "数据分层一致性检查",
        "source": "ods / dwd / quarantine",
        "desc": "校验 ODS = DWD + 隔离区 + 去重剔除 的数量守恒关系。",
        "sql": """
SELECT 'ODS 原始层'       AS layer_name, COUNT(*) AS row_count FROM ods_yellow_taxi_trips
UNION ALL
SELECT 'DWD 明细层',      COUNT(*) FROM dwd_trip_detail
UNION ALL
SELECT '异常隔离区',      COUNT(*) FROM yellow_taxi_rejects
""",
    },
    "A22": {
        "layer": "dwd",
        "name": "热门 OD 线路分析",
        "source": "dwd_trip_detail",
        "desc": "上车区 × 下车区组合的 Top 20 热门线路及平均时长与客单价。",
        "sql": """
SELECT pu_zone, do_zone, pu_borough,
       COUNT(*)                     AS trip_count,
       ROUND(AVG(duration_min), 2)  AS avg_duration,
       ROUND(AVG(total_amount), 2)  AS avg_revenue,
       ROUND(AVG(avg_speed_mph), 2) AS avg_speed
FROM dwd_trip_detail
WHERE pu_zone IS NOT NULL AND do_zone IS NOT NULL
GROUP BY pu_zone, do_zone, pu_borough
ORDER BY trip_count DESC
LIMIT 20
""",
    },
    "A23": {
        "layer": "dwd",
        "name": "里程与客单价相关性",
        "source": "dwd_trip_detail",
        "desc": "计算行程距离与总金额的皮尔逊相关系数，验证计价逻辑合理性。",
        "sql": """
SELECT COUNT(*)                          AS sample_rows,
       ROUND(CORR(trip_distance, total_amount), 4) AS corr_distance_amount,
       ROUND(CORR(duration_min, total_amount), 4)  AS corr_duration_amount,
       ROUND(AVG(total_amount / trip_distance), 4) AS avg_amount_per_mile
FROM dwd_trip_detail
WHERE trip_distance > 0
""",
    },
    "A24": {
        "layer": "dwd",
        "name": "拥堵指数分析",
        "source": "dwd_trip_detail",
        "desc": "按小时平均速度划分拥堵等级，统计各等级行程占比，近似量化路网拥堵。",
        "sql": """
SELECT trip_hour,
       COUNT(*)                            AS trip_count,
       ROUND(AVG(avg_speed_mph), 2)        AS avg_speed,
       CASE
           WHEN AVG(avg_speed_mph) < 8  THEN '严重拥堵'
           WHEN AVG(avg_speed_mph) < 12 THEN '拥堵'
           WHEN AVG(avg_speed_mph) < 20 THEN '缓行'
           ELSE '畅通'
       END                                 AS congestion_level
FROM dwd_trip_detail
GROUP BY trip_hour
ORDER BY trip_hour
""",
    },
    "A25": {
        "layer": "dwd",
        "name": "乘客数分布",
        "source": "dwd_trip_detail",
        "desc": "按乘客人数统计行程结构与占比，识别单人出行主导程度。",
        "sql": """
SELECT passenger_count,
       COUNT(*)                                             AS trip_count,
       ROUND(COUNT(*) / SUM(COUNT(*)) OVER () * 100, 2)     AS share_pct,
       ROUND(AVG(total_amount), 2)                          AS avg_revenue,
       ROUND(AVG(trip_distance), 2)                         AS avg_distance
FROM dwd_trip_detail
GROUP BY passenger_count
ORDER BY passenger_count
""",
    },
}

HEADER = """-- @id: {id}
-- @name: {name}
-- @layer: {layer}
-- @source: {source}
-- @desc: {desc}
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

"""


def main() -> int:
    created, skipped = 0, 0
    for qid, q in QUERIES.items():
        folder = ROOT / "sql" / q["layer"]
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{qid}_{q['name'].replace(' ', '')}.sql"
        if path.exists():
            skipped += 1
            continue
        path.write_text(
            HEADER.format(id=qid, name=q["name"], layer=q["layer"].upper(),
                          source=q["source"], desc=q["desc"])
            + q["sql"].strip() + "\n",
            encoding="utf-8",
        )
        created += 1
    print(f"SQL 文件生成完成：新建 {created} 个，已存在 {skipped} 个，共 {len(QUERIES)} 条查询")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
