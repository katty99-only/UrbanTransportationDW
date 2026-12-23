"""DWS 汇总层构建：从 DWD 明细生成 7 张主题汇总表。

汇总粒度：
- dws_daily_summary        出行日期 × 星期
- dws_monthly_summary      年-月
- dws_hourly_pattern       小时 × 工作日/周末
- dws_zone_summary         上车区域
- dws_revenue_summary      支付方式
- dws_trip_characteristics 距离分桶 × 时长分桶
- dws_time_period_summary  时段 × 工作日/周末
"""
from __future__ import annotations

import argparse
import json

from pyspark.sql import DataFrame, Window, functions as F

from config.settings import DWS_DIR, REPORT_DIR
from config.logging_config import setup_logging
from etl.transform import (
    day_type_col, distance_bucket_col, duration_bucket_col, payment_label_col,
)
from monitoring.task_log import TaskRecorder
from spark.jobs.build_dwd import DWD_PATH
from spark.session import get_spark, stop_spark

log = setup_logging("dws")

TABLES = [
    "dws_daily_summary", "dws_monthly_summary", "dws_hourly_pattern",
    "dws_zone_summary", "dws_revenue_summary", "dws_trip_characteristics",
    "dws_time_period_summary",
]


def _daily(dwd: DataFrame) -> DataFrame:
    return (
        dwd.groupBy("pickup_date", "weekday_name", "weekday_num", "is_weekend")
        .agg(
            F.count("*").alias("trip_count"),
            F.round(F.sum("total_amount"), 2).alias("total_revenue"),
            F.round(F.avg("fare_amount"), 2).alias("avg_fare"),
            F.round(F.avg("trip_distance"), 2).alias("avg_distance"),
            F.round(F.avg("duration_min"), 2).alias("avg_duration"),
            F.round(F.avg("avg_speed_mph"), 2).alias("avg_speed"),
            F.sum("passenger_count").alias("total_passengers"),
            F.sum(F.col("is_airport_trip").cast("int")).alias("airport_trip_count"),
            F.round(F.sum("tip_amount"), 2).alias("tip_total"),
        )
        .orderBy("pickup_date")
    )


def _monthly(dwd: DataFrame) -> DataFrame:
    return (
        dwd.groupBy("trip_year", "trip_month")
        .agg(
            F.count("*").alias("trip_count"),
            F.round(F.sum("total_amount"), 2).alias("total_revenue"),
            F.round(F.avg("trip_distance"), 2).alias("avg_distance"),
            F.round(F.avg("duration_min"), 2).alias("avg_duration"),
            F.round(F.avg("avg_speed_mph"), 2).alias("avg_speed"),
            F.round(F.avg("fare_amount"), 2).alias("avg_fare"),
            F.countDistinct("pickup_date").alias("active_days"),
            F.round(F.avg("passenger_count"), 2).alias("avg_passengers"),
        )
        .withColumn("month_label", F.concat(F.col("trip_year"), F.lit("-"),
                                            F.lpad(F.col("trip_month"), 2, "0")))
        .orderBy("trip_year", "trip_month")
    )


def _hourly(dwd: DataFrame) -> DataFrame:
    return (
        dwd.withColumn("day_type", day_type_col())
        .groupBy("trip_hour", "day_type")
        .agg(
            F.count("*").alias("trip_count"),
            F.round(F.avg("total_amount"), 2).alias("avg_revenue"),
            F.round(F.avg("duration_min"), 2).alias("avg_duration"),
            F.round(F.avg("avg_speed_mph"), 2).alias("avg_speed"),
            F.round(F.avg("trip_distance"), 2).alias("avg_distance"),
            F.round(F.avg("tip_ratio"), 4).alias("avg_tip_ratio"),
        )
        .orderBy("day_type", "trip_hour")
    )


def _zone(dwd: DataFrame) -> DataFrame:
    w = Window.orderBy(F.col("trip_count").desc())
    return (
        dwd.filter(F.col("pu_location_id").isNotNull())
        .groupBy("pu_location_id", "pu_zone", "pu_borough")
        .agg(
            F.count("*").alias("trip_count"),
            F.round(F.sum("total_amount"), 2).alias("total_revenue"),
            F.round(F.avg("trip_distance"), 2).alias("avg_distance"),
            F.round(F.avg("duration_min"), 2).alias("avg_duration"),
            F.round(F.avg("avg_speed_mph"), 2).alias("avg_speed"),
            F.sum(F.col("is_airport_trip").cast("int")).alias("airport_trip_count"),
        )
        .withColumn("demand_rank", F.row_number().over(w))
        .orderBy("demand_rank")
    )


def _revenue(dwd: DataFrame) -> DataFrame:
    total = dwd.agg(F.sum("total_amount")).collect()[0][0] or 0.0
    return (
        dwd.withColumn("payment_label", payment_label_col())
        .groupBy("payment_type", "payment_label")
        .agg(
            F.count("*").alias("trip_count"),
            F.round(F.sum("total_amount"), 2).alias("total_revenue"),
            F.round(F.sum("tip_amount"), 2).alias("tip_total"),
            F.round(F.avg("fare_amount"), 2).alias("avg_fare"),
            F.round(F.avg("tip_ratio"), 4).alias("avg_tip_ratio"),
        )
        .withColumn("revenue_share_pct",
                    F.round(F.col("total_revenue") / F.lit(total) * 100, 2))
        .orderBy(F.col("total_revenue").desc())
    )


def _trip_characteristics(dwd: DataFrame) -> DataFrame:
    return (
        dwd.withColumn("distance_bucket", distance_bucket_col())
        .withColumn("duration_bucket", duration_bucket_col())
        .groupBy("distance_bucket", "duration_bucket")
        .agg(
            F.count("*").alias("trip_count"),
            F.round(F.avg("total_amount"), 2).alias("avg_revenue"),
            F.round(F.avg("avg_speed_mph"), 2).alias("avg_speed"),
            F.round(F.avg("passenger_count"), 2).alias("avg_passengers"),
        )
        .withColumn("share_pct", F.round(
            F.col("trip_count") / F.sum("trip_count").over(Window.partitionBy()) * 100, 2))
        .orderBy(F.col("trip_count").desc())
    )


def _time_period(dwd: DataFrame) -> DataFrame:
    return (
        dwd.withColumn("day_type", day_type_col())
        .groupBy("time_period", "day_type")
        .agg(
            F.count("*").alias("trip_count"),
            F.round(F.avg("avg_speed_mph"), 2).alias("avg_speed"),
            F.round(F.avg("duration_min"), 2).alias("avg_duration"),
            F.round(F.sum("total_amount"), 2).alias("total_revenue"),
            F.round(F.avg("total_amount"), 2).alias("avg_revenue"),
        )
        .orderBy("time_period", "day_type")
    )


BUILDERS = {
    "dws_daily_summary": _daily,
    "dws_monthly_summary": _monthly,
    "dws_hourly_pattern": _hourly,
    "dws_zone_summary": _zone,
    "dws_revenue_summary": _revenue,
    "dws_trip_characteristics": _trip_characteristics,
    "dws_time_period_summary": _time_period,
}


def build_dws() -> dict:
    spark = get_spark("-DWS")
    # 注意：不在 driver 中 cache 全量 DWD（900 万行 × 37 列会撑爆 2g 堆，
    # 实测触发 OutOfMemoryError）。改为每张汇总表独立扫描 Parquet，列裁剪由
    # Catalyst 自动完成，7 次扫描总代价远低于缓存失败的代价。
    dwd = spark.read.parquet(str(DWD_PATH))
    input_rows = dwd.count()
    counts: dict[str, int] = {}

    with TaskRecorder("build_dws", "dws_build", layer="DWS",
                      params={"tables": TABLES}) as task:
        for name in TABLES:
            df = BUILDERS[name](dwd).coalesce(1)
            df.write.mode("overwrite").parquet(str(DWS_DIR / name))
            counts[name] = df.count()
            log.info("DWS 表写入 %s: %d 行", name, counts[name])
        task.set_counts(input_rows=input_rows, output_rows=sum(counts.values()))

    month_profile = (
        spark.read.parquet(str(DWS_DIR / "dws_monthly_summary"))
        .select("month_label", "trip_count", "total_revenue", "avg_distance",
                "avg_duration", "avg_speed", "active_days")
        .toPandas()
    )
    report = {
        "input_rows": input_rows,
        "tables": counts,
        "total_output_rows": sum(counts.values()),
        "month_profile": month_profile.to_dict(orient="records"),
    }
    (REPORT_DIR / "dws_build_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "month_profile"},
                     ensure_ascii=False, indent=2))
    return report


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="构建 DWS 汇总层").parse_args(argv)
    try:
        build_dws()
    finally:
        stop_spark()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
