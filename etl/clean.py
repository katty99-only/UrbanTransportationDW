"""DWD 清洗规则：数据质量标记、异常分类、去重。

规则按优先级依次判定，每行只记录一个"首要异常原因"，保证异常分类计数之和等于异常总量。
所有阈值集中在 config.settings，便于审计与调整。

清洗规则（编号与 docs/etl_design.md 一致）：
R1 REQUIRED_NULL        必填字段为空（上下车时间、上下车区域、总金额）
R2 INVALID_TIME_ORDER   下车时间早于或等于上车时间
R3 PICKUP_OUT_OF_MONTH  上车时间不属于所属数据月份（跨月边界记录，避免月度汇总污染）
R4 DURATION_OUT_OF_RANGE 行程时长 < 0.5 分钟或 > 1440 分钟
R5 DISTANCE_OUT_OF_RANGE 行程距离 < 0.1 英里或 > 100 英里
R6 AMOUNT_OUT_OF_RANGE  总金额 < 0 或 > 1000，或基础车费为负
R7 PASSENGER_OUT_OF_RANGE 乘客数为负或 > 6（空值表示未记录，保留并单独统计）
R8 INVALID_LOCATION     区域 ID 不在 1~265 有效编码范围
R9 DUPLICATE            业务主键完全重复（去重阶段处理，不计入隔离区）
"""
from __future__ import annotations

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F

from config.settings import (
    MAX_LOCATION_ID, MAX_PASSENGER_COUNT, MAX_TOTAL_AMOUNT, MAX_TRIP_DISTANCE,
    MAX_TRIP_DURATION_MIN, MIN_TOTAL_AMOUNT, MIN_TRIP_DISTANCE, MIN_TRIP_DURATION_MIN,
)

REJECT_REASONS = {
    "REQUIRED_NULL": "必填字段为空",
    "INVALID_TIME_ORDER": "下车时间不晚于上车时间",
    "PICKUP_OUT_OF_MONTH": "上车时间超出所属月份窗口",
    "DURATION_OUT_OF_RANGE": "行程时长异常",
    "DISTANCE_OUT_OF_RANGE": "行程距离异常",
    "AMOUNT_OUT_OF_RANGE": "金额异常",
    "PASSENGER_OUT_OF_RANGE": "乘客数量异常",
    "INVALID_LOCATION": "区域编码无效",
}

DEDUPE_KEY = [
    "VendorID", "tpep_pickup_datetime", "tpep_dropoff_datetime",
    "PULocationID", "DOLocationID", "trip_distance", "total_amount",
]


def normalize_types(df: DataFrame) -> DataFrame:
    """统一字段类型；非法字符串转 NULL（ANSI 关闭，cast 返回 null 而非报错）。"""
    df = (
        df.withColumn("VendorID", F.col("VendorID").cast("int"))
        .withColumn("tpep_pickup_datetime", F.to_timestamp("tpep_pickup_datetime"))
        .withColumn("tpep_dropoff_datetime", F.to_timestamp("tpep_dropoff_datetime"))
        .withColumn("passenger_count", F.col("passenger_count").cast("int"))
        .withColumn("trip_distance", F.col("trip_distance").cast("double"))
        .withColumn("RatecodeID", F.col("RatecodeID").cast("int"))
        .withColumn("store_and_fwd_flag", F.trim(F.col("store_and_fwd_flag")))
        .withColumn("PULocationID", F.col("PULocationID").cast("int"))
        .withColumn("DOLocationID", F.col("DOLocationID").cast("int"))
        .withColumn("payment_type", F.col("payment_type").cast("int"))
    )
    for c in ("fare_amount", "extra", "mta_tax", "tip_amount", "tolls_amount",
              "improvement_surcharge", "total_amount", "congestion_surcharge",
              "Airport_fee"):
        df = df.withColumn(c, F.col(c).cast("double"))
    return df


def tag_rejects(df: DataFrame) -> DataFrame:
    """为每行打上首要异常原因（reject_reason），无异常为 NULL。"""
    month_start = F.to_timestamp(F.concat(F.col("data_month"), F.lit("-01 00:00:00")))
    window_end = F.add_months(month_start, 1)

    dur_min = (
        F.unix_timestamp("tpep_dropoff_datetime") - F.unix_timestamp("tpep_pickup_datetime")
    ) / 60.0

    return df.withColumn(
        "reject_reason",
        F.when(
            F.col("tpep_pickup_datetime").isNull()
            | F.col("tpep_dropoff_datetime").isNull()
            | F.col("PULocationID").isNull()
            | F.col("DOLocationID").isNull()
            | F.col("total_amount").isNull(),
            F.lit("REQUIRED_NULL"),
        ).when(
            F.col("tpep_dropoff_datetime") <= F.col("tpep_pickup_datetime"),
            F.lit("INVALID_TIME_ORDER"),
        ).when(
            (F.col("tpep_pickup_datetime") < month_start)
            | (F.col("tpep_pickup_datetime") >= window_end),
            F.lit("PICKUP_OUT_OF_MONTH"),
        ).when(
            (dur_min < MIN_TRIP_DURATION_MIN) | (dur_min > MAX_TRIP_DURATION_MIN),
            F.lit("DURATION_OUT_OF_RANGE"),
        ).when(
            F.col("trip_distance").isNull()
            | (F.col("trip_distance") < MIN_TRIP_DISTANCE)
            | (F.col("trip_distance") > MAX_TRIP_DISTANCE),
            F.lit("DISTANCE_OUT_OF_RANGE"),
        ).when(
            (F.col("total_amount") < MIN_TOTAL_AMOUNT)
            | (F.col("total_amount") > MAX_TOTAL_AMOUNT)
            | (F.col("fare_amount") < 0),
            F.lit("AMOUNT_OUT_OF_RANGE"),
        ).when(
            (F.col("passenger_count") < 0)
            | (F.col("passenger_count") > MAX_PASSENGER_COUNT),
            F.lit("PASSENGER_OUT_OF_RANGE"),
        ).when(
            (F.col("PULocationID") < 1) | (F.col("PULocationID") > MAX_LOCATION_ID)
            | (F.col("DOLocationID") < 1) | (F.col("DOLocationID") > MAX_LOCATION_ID),
            F.lit("INVALID_LOCATION"),
        ).otherwise(F.lit(None).cast("string")),
    )


def reject_summary(df: DataFrame) -> dict[str, int]:
    """按异常原因统计数量（一次聚合）。"""
    rows = (
        df.filter(F.col("reject_reason").isNotNull())
        .groupBy("reject_reason")
        .count()
        .collect()
    )
    return {r["reject_reason"]: int(r["count"]) for r in rows}


def flag_null_columns(df: DataFrame, key_columns: list[str]) -> dict[str, int]:
    """统计关键字段空值数量，用于字段完整性质量检查（一次聚合）。"""
    agg_exprs = [F.sum(F.when(F.col(c).isNull(), 1).otherwise(0)).alias(c) for c in key_columns]
    row = df.agg(*agg_exprs).collect()[0]
    return {c: int(row[c] or 0) for c in key_columns}


def dedupe(df: DataFrame) -> tuple[DataFrame, int]:
    """按业务主键去重，返回 (去重后数据, 重复行数)。"""
    before = df.count()
    after_df = df.dropDuplicates(DEDUPE_KEY)
    after = after_df.count()
    return after_df, before - after


def quality_condition_expr(condition: str) -> Column:
    """把简单 SQL 条件转换为 Column，供测试与质量检查复用。"""
    return F.expr(condition)
