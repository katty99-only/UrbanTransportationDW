"""数据接入测试：下载清单、文件完整性、字段结构、批次登记。"""
from __future__ import annotations

import json

import pytest
import pyarrow.parquet as pq

from config.settings import DEFAULT_MONTHS, RAW_DIR
from spark.jobs.build_ods import RAW_COLUMNS


def test_manifest_exists():
    path = RAW_DIR / "_manifest.json"
    assert path.exists(), "下载清单不存在，请先执行 python -m ingestion.download"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["dataset_id"] == "nyc_tlc_yellow_taxi"
    assert len(data["files"]) >= 1


def test_manifest_months_cover_configured_months():
    data = json.loads((RAW_DIR / "_manifest.json").read_text(encoding="utf-8"))
    months = {f["month"] for f in data["files"]}
    assert set(DEFAULT_MONTHS) <= months


@pytest.mark.parametrize("month", DEFAULT_MONTHS)
def test_raw_file_columns_match_expected(month):
    path = RAW_DIR / f"yellow_tripdata_{month}.parquet"
    if not path.exists():
        pytest.skip(f"{month} 数据文件不存在")
    names = list(pq.ParquetFile(path).schema_arrow.names)
    assert [c for c in RAW_COLUMNS if c not in names] == []
    assert len(names) == 19


@pytest.mark.parametrize("month", DEFAULT_MONTHS)
def test_raw_file_row_count_positive(month):
    path = RAW_DIR / f"yellow_tripdata_{month}.parquet"
    if not path.exists():
        pytest.skip(f"{month} 数据文件不存在")
    rows = pq.ParquetFile(path).metadata.num_rows
    assert rows > 100_000, f"{month} 行数异常: {rows}"


def test_zone_lookup_downloaded():
    import csv

    path = RAW_DIR / "taxi_zone_lookup.csv"
    assert path.exists()
    # 官方文件带引号，用 csv 模块解析而不是直接按字符串前缀判断
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    assert len(rows) >= 261
    assert rows[0] == ["LocationID", "Borough", "Zone", "service_zone"]
    assert len({r[0] for r in rows[1:]}) >= 260


def test_manifest_sha256_format():
    data = json.loads((RAW_DIR / "_manifest.json").read_text(encoding="utf-8"))
    for f in data["files"]:
        assert len(f["sha256"]) == 64
        assert f["source_url"].startswith("https://")
