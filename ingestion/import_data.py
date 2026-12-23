"""原始数据接入校验（不依赖 Spark，使用 pyarrow 元数据快速读取）。

用途：
1. 下载后立即验证文件是否可用（列名、行数、大小、时间范围）；
2. 生成数据接入说明（data/reports/raw_validation.json）；
3. 为 ODS 落地提供批次信息。
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq

from config.settings import DATASET_ID, DATASET_NAME, RAW_DIR, REPORT_DIR, TLC_PAGE_URL
from config.logging_config import setup_logging
from ingestion.download import MANIFEST_PATH
from spark.jobs.build_ods import RAW_COLUMNS

log = setup_logging("ingest")


def _stats(parquet_path: Path, column: str) -> dict | None:
    pf = pq.ParquetFile(parquet_path)
    for rg in range(pf.num_row_groups):
        idx = pf.schema_arrow.names.index(column)
        st = pf.metadata.row_group(rg).column(idx).statistics
        if st is not None and st.has_min_max:
            return {"min": str(st.min), "max": str(st.max)}
    return None


def validate_file(parquet_path: Path) -> dict:
    pf = pq.ParquetFile(parquet_path)
    names = list(pf.schema_arrow.names)
    missing = [c for c in RAW_COLUMNS if c not in names]
    extra = [c for c in names if c not in RAW_COLUMNS]
    rows = pf.metadata.num_rows
    return {
        "file_name": parquet_path.name,
        "rows": rows,
        "row_groups": pf.num_row_groups,
        "size_mb": round(parquet_path.stat().st_size / 1e6, 2),
        "columns": len(names),
        "missing_columns": missing,
        "extra_columns": extra,
        "pickup_range": _stats(parquet_path, "tpep_pickup_datetime"),
        "dropoff_range": _stats(parquet_path, "tpep_dropoff_datetime"),
        "schema_ok": not missing,
    }


def validate_all() -> dict:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    files = []
    total_rows = 0
    for f in manifest["files"]:
        path = RAW_DIR / f["file_name"]
        info = validate_file(path)
        f.update({"rows": info["rows"], "schema_ok": info["schema_ok"],
                  "pickup_range": info["pickup_range"]})
        files.append(info)
        total_rows += info["rows"]
    zone_path = RAW_DIR / "taxi_zone_lookup.csv"
    zone_info = {"exists": zone_path.exists(),
                 "size_bytes": zone_path.stat().st_size if zone_path.exists() else 0}
    report = {
        "dataset_id": DATASET_ID,
        "dataset_name": DATASET_NAME,
        "source_page": TLC_PAGE_URL,
        "validated_at": datetime.now().isoformat(timespec="seconds"),
        "file_count": len(files),
        "total_rows": total_rows,
        "months": [f["month"] for f in manifest["files"]],
        "files": files,
        "zone_lookup": zone_info,
        "all_schema_ok": all(f["schema_ok"] for f in files),
    }
    out = REPORT_DIR / "raw_validation.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("原始数据校验完成：%d 个文件，%d 行，字段一致=%s",
             len(files), total_rows, report["all_schema_ok"])
    return report


if __name__ == "__main__":
    print(json.dumps(validate_all(), ensure_ascii=False, indent=2))
