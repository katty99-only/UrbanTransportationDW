"""ETL 清洗规则测试：每条规则都至少有一个真实数据用例或构造边界用例。"""
from __future__ import annotations

import pytest
from pyspark.sql import Row
from pyspark.sql.types import (
    DoubleType, IntegerType, StringType, StructField, StructType, TimestampType,
)

from etl.clean import dedupe, normalize_types, reject_summary, tag_rejects
from etl.transform import distance_bucket_col, duration_bucket_col

BASE = dict(
    VendorID=1, tpep_pickup_datetime=None, tpep_dropoff_datetime=None,
    passenger_count=1, trip_distance=2.0, RatecodeID=1, store_and_fwd_flag="N",
    PULocationID=100, DOLocationID=200, payment_type=1, fare_amount=10.0, extra=0.5,
    mta_tax=0.5, tip_amount=2.0, tolls_amount=0.0, improvement_surcharge=0.3,
    total_amount=13.3, congestion_surcharge=0.0, Airport_fee=0.0, data_month="2024-01",
)


def _row(**kw):
    from datetime import datetime
    data = dict(BASE)
    data["tpep_pickup_datetime"] = datetime(2024, 1, 15, 8, 30)
    data["tpep_dropoff_datetime"] = datetime(2024, 1, 15, 8, 50)
    data.update(kw)
    return Row(**data)


@pytest.fixture(scope="module")
def rule_df(spark):
    from datetime import datetime
    rows = [
        _row(),                                                   # 正常
        _row(PULocationID=None),                                  # R1 必填为空
        _row(tpep_dropoff_datetime=datetime(2024, 1, 15, 8, 29)),  # R2 时间倒序
        _row(tpep_pickup_datetime=datetime(2023, 6, 1, 9, 0),
             tpep_dropoff_datetime=datetime(2023, 6, 1, 9, 20)),  # R3 超出月份窗口
        _row(tpep_dropoff_datetime=datetime(2024, 1, 15, 8, 30, 10)),  # R4 时长 10 秒（<0.5 分钟）
        _row(trip_distance=0.02),                                 # R5 距离过小
        _row(total_amount=5000.0),                                # R6 金额过大
        _row(passenger_count=9),                                  # R7 乘客数异常
        _row(PULocationID=999),                                   # R8 区域编码无效
    ]
    return spark.createDataFrame(rows)


def test_each_rule_triggers_once(rule_df):
    summary = reject_summary(tag_rejects(rule_df))
    assert summary.get("REQUIRED_NULL") == 1
    assert summary.get("INVALID_TIME_ORDER") == 1
    assert summary.get("PICKUP_OUT_OF_MONTH") == 1
    assert summary.get("DURATION_OUT_OF_RANGE") == 1
    assert summary.get("DISTANCE_OUT_OF_RANGE") == 1
    assert summary.get("AMOUNT_OUT_OF_RANGE") == 1
    assert summary.get("PASSENGER_OUT_OF_RANGE") == 1
    assert summary.get("INVALID_LOCATION") == 1
    assert sum(summary.values()) == 8


def test_tag_rejects_keeps_valid_rows(rule_df):
    tagged = tag_rejects(rule_df)
    assert tagged.count() == 9
    assert tagged.filter(tagged["reject_reason"].isNull()).count() == 1


def test_normalize_types_casts_strings(spark):
    schema = StructType([
        StructField("VendorID", StringType(), True),
        StructField("tpep_pickup_datetime", StringType(), True),
        StructField("tpep_dropoff_datetime", StringType(), True),
        StructField("passenger_count", StringType(), True),
        StructField("trip_distance", StringType(), True),
        StructField("RatecodeID", StringType(), True),
        StructField("store_and_fwd_flag", StringType(), True),
        StructField("PULocationID", StringType(), True),
        StructField("DOLocationID", StringType(), True),
        StructField("payment_type", StringType(), True),
        *[StructField(c, StringType(), True) for c in
          ("fare_amount", "extra", "mta_tax", "tip_amount", "tolls_amount",
           "improvement_surcharge", "total_amount", "congestion_surcharge", "Airport_fee")],
    ])
    df = spark.createDataFrame([("1", "2024-01-01 00:00:00", "2024-01-01 00:20:00", "2",
                                 "3.5", "1", "N", "100", "200", "1",
                                 "10.0", "0", "0.5", "1.0", "0", "0.3", "12.8", "0", "0")],
                                schema)
    typed = normalize_types(df)
    assert dict(typed.dtypes)["trip_distance"] == "double"
    assert dict(typed.dtypes)["tpep_pickup_datetime"] == "timestamp"
    assert typed.collect()[0]["passenger_count"] == 2


def test_dedupe_removes_exact_duplicates(spark):
    r = _row()
    df = spark.createDataFrame([r, r, _row(trip_distance=3.0)])
    deduped, removed = dedupe(df)
    assert deduped.count() == 2
    assert removed == 1


def test_distance_and_duration_buckets(spark):
    from pyspark.sql import functions as F

    r = _row()
    df = spark.createDataFrame([r]).withColumn("trip_distance", F.lit(4.2)) \
        .withColumn("duration_min", F.lit(12.0))
    out = df.select(distance_bucket_col().alias("d"), duration_bucket_col().alias("t")).collect()[0]
    assert out["d"] == "3-5 mi"
    assert out["t"] == "10-20 min"


def test_sample_real_data_has_rejects(sample_spark_df):
    """真实数据中确实存在异常，验证规则不是空转。"""
    summary = reject_summary(tag_rejects(normalize_types(sample_spark_df)))
    assert sum(summary.values()) > 0
