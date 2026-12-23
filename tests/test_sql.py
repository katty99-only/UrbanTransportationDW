"""SQL 分析中心测试：25 条查询文件完整性 + 在真实数据样本上逐条真实执行。"""
from __future__ import annotations

import re

import pytest

from config.settings import SQL_DIR

pytestmark = pytest.mark.spark

META_RE = re.compile(r"^-- @(id|name|layer|source|desc):\s*(.+)$", re.M)


def _sql_files():
    return sorted((SQL_DIR / "dwd").glob("A*.sql")) + sorted((SQL_DIR / "dws").glob("A*.sql"))


def test_at_least_20_queries():
    files = _sql_files()
    assert len(files) >= 20, f"仅 {len(files)} 条查询"


def test_every_query_has_metadata():
    for f in _sql_files():
        meta = dict(META_RE.findall(f.read_text(encoding="utf-8")))
        assert meta.get("id"), f"{f.name} 缺少 @id"
        assert meta.get("name"), f"{f.name} 缺少 @name"
        assert meta.get("layer") in ("DWD", "DWS")
        assert len(meta.get("desc", "")) >= 6


def test_query_ids_unique():
    ids = [f.stem.split("_")[0] for f in _sql_files()]
    assert len(ids) == len(set(ids))


@pytest.fixture(scope="module")
def sample_views(spark, sample_spark_df, dwd_sample_df, tmp_path_factory):
    tmp = tmp_path_factory.mktemp("views")
    sample_spark_df.write.mode("overwrite").parquet(str(tmp / "ods"))
    dwd_sample_df.write.mode("overwrite").parquet(str(tmp / "dwd"))

    from etl.clean import normalize_types, tag_rejects
    tagged = tag_rejects(normalize_types(sample_spark_df))
    rejects = tagged.filter(tagged["reject_reason"].isNotNull())
    rejects.write.mode("overwrite").parquet(str(tmp / "rejects"))

    spark.read.parquet(str(tmp / "ods")).createOrReplaceTempView("ods_yellow_taxi_trips")
    spark.read.parquet(str(tmp / "dwd")).createOrReplaceTempView("dwd_trip_detail")
    spark.read.parquet(str(tmp / "rejects")).createOrReplaceTempView("yellow_taxi_rejects")

    from config.settings import DWS_DIR
    for name in ["dws_daily_summary", "dws_monthly_summary", "dws_hourly_pattern",
                 "dws_zone_summary", "dws_revenue_summary", "dws_trip_characteristics",
                 "dws_time_period_summary"]:
        path = DWS_DIR / name
        if path.exists():
            spark.read.parquet(str(path)).createOrReplaceTempView(name)
    yield


@pytest.mark.parametrize("sql_file", _sql_files(), ids=lambda p: p.stem.split("_")[0])
def test_query_executes_on_real_sample(spark, sample_views, sql_file):
    text = sql_file.read_text(encoding="utf-8")
    sql = "\n".join(l for l in text.splitlines() if not l.strip().startswith("--"))
    # DWS 视图不存在时跳过（数仓未构建）
    needed = re.findall(r"\bdws_[a-z_]+\b", sql)
    for v in needed:
        if v not in [t.name for t in spark.catalog.listTables()]:
            pytest.skip(f"{v} 未构建")
    df = spark.sql(sql)
    assert df.columns, "查询无输出列"
    assert df.count() >= 0
