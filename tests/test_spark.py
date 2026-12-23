"""Spark 真实执行测试：DataFrame 转换、Spark SQL、Parquet 落盘、多表关联。"""
from __future__ import annotations

import pytest

from etl.transform import DWD_COLUMNS


pytestmark = pytest.mark.spark


def test_dataframe_api_and_parquet_roundtrip(spark, tmp_path):
    df = spark.createDataFrame([(1, "a", 3.5), (2, "b", 7.0)], ["id", "k", "v"])
    out = tmp_path / "t.parquet"
    df.write.mode("overwrite").parquet(str(out))
    back = spark.read.parquet(str(out))
    assert back.count() == 2
    assert back.agg({"v": "sum"}).collect()[0][0] == 10.5


def test_spark_sql_aggregation(spark):
    df = spark.createDataFrame([(1, "工作日", 10), (2, "工作日", 20), (3, "周末", 5)],
                               ["id", "day_type", "trips"])
    df.createOrReplaceTempView("t_demo")
    rows = spark.sql("""
        SELECT day_type, SUM(trips) AS total
        FROM t_demo GROUP BY day_type ORDER BY total DESC
    """).collect()
    assert rows[0]["day_type"] == "工作日"
    assert rows[0]["total"] == 30
    assert rows[1]["total"] == 5


def test_dwd_pipeline_produces_design_columns(spark, dwd_sample_df):
    assert dwd_sample_df.count() > 0
    assert set(DWD_COLUMNS) == set(dwd_sample_df.columns)
    row = dwd_sample_df.select("weekday_num", "is_weekend", "duration_min",
                               "avg_speed_mph", "pu_zone", "trip_id").first()
    assert 1 <= row["weekday_num"] <= 7
    assert isinstance(row["is_weekend"], bool)
    assert row["duration_min"] > 0
    assert len(row["trip_id"]) == 64


def test_broadcast_join_zone_lookup(spark, dwd_sample_df):
    boroughs = {r[0] for r in dwd_sample_df.select("pu_borough").distinct().collect()}
    assert "Manhattan" in boroughs or "Queens" in boroughs


def test_weekly_partition_written(spark, dwd_sample_df, tmp_path):
    out = tmp_path / "dwd"
    dwd_sample_df.write.mode("overwrite").partitionBy("data_month").parquet(str(out))
    parts = [p.name for p in out.iterdir() if p.is_dir()]
    assert any(p.startswith("data_month=") for p in parts)
    assert spark.read.parquet(str(out)).count() == dwd_sample_df.count()


def test_window_and_lag_functions(spark):
    df = spark.createDataFrame([("2024-01", 100), ("2024-02", 120), ("2024-03", 90)],
                               ["month_label", "trip_count"])
    df.createOrReplaceTempView("t_month")
    rows = spark.sql("""
        SELECT month_label, trip_count,
               LAG(trip_count) OVER (ORDER BY month_label) AS prev
        FROM t_month ORDER BY month_label
    """).collect()
    assert rows[0]["prev"] is None
    assert rows[1]["prev"] == 100
    assert rows[2]["prev"] == 120
