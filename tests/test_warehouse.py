"""数据仓库测试：四层目录完整性、行列数量、分区与字段结构、汇总一致性。"""
from __future__ import annotations

import pyarrow.parquet as pq
import pytest

from config.settings import DWD_DIR, DWS_DIR, ADS_DIR
from etl.transform import DWD_COLUMNS

from pyspark.sql import functions as F


pytestmark = pytest.mark.integration


@pytest.mark.parametrize("table_dir", ["data/ods/ods_yellow_taxi_trips",
                                       "data/dwd/dwd_trip_detail",
                                       "data/quarantine/yellow_taxi_rejects"])
def test_partitioned_layer_exists(table_dir):
    from config.settings import PROJECT_ROOT
    path = PROJECT_ROOT / table_dir
    if not path.exists():
        pytest.skip(f"{table_dir} 未构建")
    parts = [p for p in path.rglob("data_month=*") if p.is_dir()]
    assert len(parts) >= 1
    assert list(path.rglob("*.parquet"))


def test_dwd_has_all_design_columns():
    files = list((DWD_DIR / "dwd_trip_detail").rglob("*.parquet"))
    if not files:
        pytest.skip("DWD 未构建")
    names = pq.ParquetFile(files[0]).schema_arrow.names
    # data_month 是分区列，只存在于目录名（data_month=2024-01），不在文件 schema 内
    partition_cols = ["data_month"] if "data_month=" in str(files[0]) else []
    missing = [c for c in DWD_COLUMNS if c not in names and c not in partition_cols]
    assert missing == []


def test_dws_tables_non_empty():
    for name in ["dws_daily_summary", "dws_monthly_summary", "dws_hourly_pattern",
                 "dws_zone_summary", "dws_revenue_summary", "dws_trip_characteristics",
                 "dws_time_period_summary"]:
        path = DWS_DIR / name
        if not path.exists():
            pytest.skip(f"{name} 未构建")
        files = list(path.rglob("*.parquet"))
        rows = sum(pq.ParquetFile(f).metadata.num_rows for f in files)
        assert rows > 0, f"{name} 为空表"


def test_ads_tables_non_empty():
    expected = ["ads_kpi_overview", "ads_daily_trend", "ads_monthly_trend",
                "ads_hourly_demand", "ads_peak_periods", "ads_zone_ranking",
                "ads_weekday_vs_weekend", "ads_payment_mix",
                "ads_distance_distribution", "ads_demand_heatmap", "ads_top_routes"]
    missing = [t for t in expected if not (ADS_DIR / t).exists()]
    if missing:
        pytest.skip(f"ADS 未构建完成: {missing}")
    for t in expected:
        files = list((ADS_DIR / t).rglob("*.parquet"))
        rows = sum(pq.ParquetFile(f).metadata.num_rows for f in files)
        assert rows > 0, f"{t} 为空"


def test_daily_summary_matches_dwd_total(spark, warehouse_ready):
    if not warehouse_ready:
        pytest.skip("数仓未构建")
    from config.settings import DWD_DIR
    dwd_rows = sum(pq.ParquetFile(f).metadata.num_rows
                   for f in (DWD_DIR / "dwd_trip_detail").rglob("*.parquet"))
    daily = spark.read.parquet(str(DWS_DIR / "dws_daily_summary"))
    total = daily.agg({"trip_count": "sum"}).collect()[0][0]
    assert int(total) == dwd_rows


def test_dwd_strictly_within_month_window(spark, warehouse_ready):
    if not warehouse_ready:
        pytest.skip("数仓未构建")
    dwd = spark.read.parquet(str(DWD_DIR / "dwd_trip_detail"))
    bad = dwd.filter(
        F.date_format(F.col("pickup_datetime"), "yyyy-MM") != F.col("data_month")
    ).count()
    assert bad == 0
