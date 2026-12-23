"""pytest 共享夹具：真实 SparkSession、真实数据样本、数仓路径。"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import (  # noqa: E402
    ADS_DIR, DWD_DIR, DWS_DIR, ODS_DIR, QUARANTINE_DIR, RAW_DIR,
)
from etl.transform import enrich, read_zone_lookup  # noqa: E402
from etl.clean import normalize_types, tag_rejects  # noqa: E402
from spark.session import get_spark, stop_spark  # noqa: E402

SAMPLE_MONTH = "2024-01"
SAMPLE_ROWS = 20000


@pytest.fixture(scope="session")
def spark():
    s = get_spark("-pytest")
    yield s
    stop_spark()


@pytest.fixture(scope="session")
def sample_pdf() -> pd.DataFrame:
    """从真实原始 Parquet 取 2 万行「属于该数据月份」的记录（非合成数据）。

    说明：这里只用于断言行数/列名等轻量检查。经 pandas 中转的 datetime 会在
    createDataFrame 时按 JVM 默认时区重新解释，导致时间整体偏移，因此规则测试
    改用 sample_spark_df（由 Spark 直接读取 Parquet，与 ODS/DWD 管线口径一致）。
    """
    path = RAW_DIR / f"yellow_tripdata_{SAMPLE_MONTH}.parquet"
    if not path.exists():
        pytest.skip("原始数据未下载")
    pdf = pq.read_table(path).to_pandas()
    ts = pd.to_datetime(pdf["tpep_pickup_datetime"])
    mask = (ts >= pd.Timestamp(f"{SAMPLE_MONTH}-01")) & (
        ts < pd.Timestamp(f"{SAMPLE_MONTH}-01") + pd.DateOffset(months=1))
    pdf = pdf.loc[mask].head(SAMPLE_ROWS).reset_index(drop=True)
    pdf["data_month"] = SAMPLE_MONTH
    return pdf


@pytest.fixture(scope="session")
def sample_spark_df(spark):
    """由 Spark 直接读取真实 Parquet 得到样本，避免 pandas → Spark 的时区重解释。"""
    from pyspark.sql import functions as F

    path = RAW_DIR / f"yellow_tripdata_{SAMPLE_MONTH}.parquet"
    if not path.exists():
        pytest.skip("原始数据未下载")
    start = F.lit(f"{SAMPLE_MONTH}-01 00:00:00").cast("timestamp")
    end = F.add_months(start, 1)
    return (
        spark.read.parquet(str(path))
        .filter((F.col("tpep_pickup_datetime") >= start)
                & (F.col("tpep_pickup_datetime") < end))
        .limit(SAMPLE_ROWS)
        .withColumn("data_month", F.lit(SAMPLE_MONTH))
    )


@pytest.fixture(scope="session")
def dwd_sample_df(spark, sample_spark_df):
    zone = read_zone_lookup(spark, str(RAW_DIR / "taxi_zone_lookup.csv"))
    typed = normalize_types(sample_spark_df)
    tagged = tag_rejects(typed)
    valid = tagged.filter(tagged["reject_reason"].isNull()).drop("reject_reason")
    return enrich(valid, zone)


@pytest.fixture(scope="session")
def warehouse_ready() -> bool:
    return (DWD_DIR / "dwd_trip_detail").exists() and (DWS_DIR / "dws_daily_summary").exists()


@pytest.fixture(scope="session")
def layers() -> dict[str, Path]:
    return {"ODS": ODS_DIR, "DWD": DWD_DIR, "DWS": DWS_DIR, "ADS": ADS_DIR,
            "QUARANTINE": QUARANTINE_DIR}
