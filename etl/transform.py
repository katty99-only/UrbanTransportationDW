"""DWD 明细层转换：派生时间/速度/比率指标，关联出租车区域字典。"""
from __future__ import annotations

from pyspark.sql import DataFrame, functions as F
from pyspark.sql.types import IntegerType, StringType, StructField, StructType

from config.settings import AIRPORT_LOCATION_IDS, TIME_PERIOD_BOUNDS

WEEKDAY_NAME = {
    1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日",
}
PAYMENT_LABEL = {
    0: "灵活付费", 1: "信用卡", 2: "现金", 3: "免费", 4: "争议", 5: "未知", 6: "作废",
}

ZONE_SCHEMA = StructType([
    StructField("LocationID", IntegerType(), True),
    StructField("Borough", StringType(), True),
    StructField("Zone", StringType(), True),
    StructField("service_zone", StringType(), True),
])

DWD_COLUMNS = [
    "trip_id", "data_month",
    "vendor_id", "pickup_datetime", "dropoff_datetime", "passenger_count",
    "trip_distance", "ratecode_id", "store_and_fwd_flag", "pu_location_id",
    "do_location_id", "payment_type", "fare_amount", "extra", "mta_tax",
    "tip_amount", "tolls_amount", "improvement_surcharge", "total_amount",
    "congestion_surcharge", "airport_fee",
    "pickup_date", "trip_year", "trip_month", "trip_hour", "weekday_num",
    "weekday_name", "is_weekend", "time_period", "duration_min", "avg_speed_mph",
    "tip_ratio", "is_airport_trip", "pu_zone", "pu_borough", "do_zone", "do_borough",
]


def read_zone_lookup(spark, path: str) -> DataFrame:
    return (
        spark.read.option("header", True).option("inferSchema", False)
        .schema(ZONE_SCHEMA).csv(path)
    )


def _time_period_col(hour_col: str = "trip_hour") -> F.Column:
    expr = "CASE "
    for label, start, end in TIME_PERIOD_BOUNDS:
        expr += f"WHEN {hour_col} >= {start} AND {hour_col} < {end} THEN '{label}' "
    expr += "ELSE '未知' END"
    return F.expr(expr)


def enrich(df: DataFrame, zone_df: DataFrame) -> DataFrame:
    """在清洗通过的明细上生成业务派生字段，并关联上下车区域名称。"""
    dur = (F.unix_timestamp("tpep_dropoff_datetime") - F.unix_timestamp("tpep_pickup_datetime")) / 60.0

    base = (
        df.withColumn("vendor_id", F.col("VendorID"))
        .withColumn("pickup_datetime", F.col("tpep_pickup_datetime"))
        .withColumn("dropoff_datetime", F.col("tpep_dropoff_datetime"))
        .withColumn("ratecode_id", F.col("RatecodeID"))
        .withColumn("pu_location_id", F.col("PULocationID"))
        .withColumn("do_location_id", F.col("DOLocationID"))
        .withColumn("airport_fee", F.col("Airport_fee"))
        .withColumn("pickup_date", F.to_date("tpep_pickup_datetime"))
        .withColumn("trip_year", F.year("tpep_pickup_datetime"))
        .withColumn("trip_month", F.month("tpep_pickup_datetime"))
        .withColumn("trip_hour", F.hour("tpep_pickup_datetime"))
        # Spark dayofweek: 1=周日 ... 7=周六，转换为 ISO 1=周一 ... 7=周日
        .withColumn("weekday_num", ((F.dayofweek("tpep_pickup_datetime") + 5) % 7 + 1).cast("int"))
        .withColumn("weekday_name", F.element_at(
            F.array(*[F.lit(WEEKDAY_NAME[i]) for i in range(1, 8)]), F.col("weekday_num")))
        .withColumn("is_weekend", F.when(F.col("weekday_num") >= 6, F.lit(True))
                    .otherwise(F.lit(False)))
        .withColumn("time_period", _time_period_col("trip_hour"))
        .withColumn("duration_min", F.round(dur, 2))
        .withColumn(
            "avg_speed_mph",
            F.round(F.when(dur > 0, F.col("trip_distance") / (dur / 60.0)), 2),
        )
        .withColumn(
            "tip_ratio",
            F.round(
                F.when(F.col("total_amount") > 0,
                       F.col("tip_amount") / F.col("total_amount")), 4),
        )
        .withColumn(
            "is_airport_trip",
            F.col("PULocationID").isin(sorted(AIRPORT_LOCATION_IDS))
            | F.col("DOLocationID").isin(sorted(AIRPORT_LOCATION_IDS)),
        )
    )

    pu = zone_df.select(
        F.col("LocationID").alias("pu_location_id"),
        F.col("Zone").alias("pu_zone"),
        F.col("Borough").alias("pu_borough"),
    )
    do = zone_df.select(
        F.col("LocationID").alias("do_location_id"),
        F.col("Zone").alias("do_zone"),
        F.col("Borough").alias("do_borough"),
    )
    joined = (
        base.join(F.broadcast(pu), on="pu_location_id", how="left")
        .join(F.broadcast(do), on="do_location_id", how="left")
        .withColumn(
            "trip_id",
            F.sha2(F.concat_ws("|", "vendor_id", "pickup_datetime", "dropoff_datetime",
                               "pu_location_id", "do_location_id",
                               F.round("trip_distance", 2).cast("string"),
                               F.round("total_amount", 2).cast("string")), 256),
        )
    )
    return joined.select(*DWD_COLUMNS)


def payment_label_col(col: str = "payment_type") -> F.Column:
    expr = "CASE "
    for k, v in PAYMENT_LABEL.items():
        expr += f"WHEN {col} = {k} THEN '{v}' "
    expr += "ELSE '其他' END"
    return F.expr(expr)


def distance_bucket_col(col: str = "trip_distance") -> F.Column:
    return (
        F.when(F.col(col) < 1, F.lit("0-1 mi"))
        .when(F.col(col) < 3, F.lit("1-3 mi"))
        .when(F.col(col) < 5, F.lit("3-5 mi"))
        .when(F.col(col) < 10, F.lit("5-10 mi"))
        .when(F.col(col) < 20, F.lit("10-20 mi"))
        .otherwise(F.lit("20+ mi"))
    )


def duration_bucket_col(col: str = "duration_min") -> F.Column:
    return (
        F.when(F.col(col) < 5, F.lit("0-5 min"))
        .when(F.col(col) < 10, F.lit("5-10 min"))
        .when(F.col(col) < 20, F.lit("10-20 min"))
        .when(F.col(col) < 40, F.lit("20-40 min"))
        .when(F.col(col) < 60, F.lit("40-60 min"))
        .otherwise(F.lit("60+ min"))
    )


def day_type_col(col: str = "is_weekend") -> F.Column:
    return F.when(F.col(col), F.lit("周末")).otherwise(F.lit("工作日"))
