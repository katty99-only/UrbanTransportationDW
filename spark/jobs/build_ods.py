"""ODS 层构建：把原始 Parquet 文件登记入库并落地为 ODS（保留原始字段 + 批次/来源元数据）。

设计原则：
- 原始文件不修改、不覆盖（data/raw 只读使用）；
- ODS 只做类型确认与元数据补充，不做业务清洗；
- 每个文件一个导入批次，记录来源 URL、文件大小、行数、时间。
"""
from __future__ import annotations

import argparse
import json

from pyspark.sql import functions as F

from config.settings import DATASET_ID, DATASET_NAME, ODS_DIR, RAW_DIR, TLC_PAGE_URL
from config.logging_config import setup_logging
from ingestion.download import MANIFEST_PATH
from monitoring.task_log import record_batch, register_dataset, TaskRecorder
from spark.session import get_spark, stop_spark

log = setup_logging("ods")

ODS_TABLE = "ods_yellow_taxi_trips"
ODS_PATH = ODS_DIR / ODS_TABLE

RAW_COLUMNS = [
    "VendorID", "tpep_pickup_datetime", "tpep_dropoff_datetime", "passenger_count",
    "trip_distance", "RatecodeID", "store_and_fwd_flag", "PULocationID",
    "DOLocationID", "payment_type", "fare_amount", "extra", "mta_tax",
    "tip_amount", "tolls_amount", "improvement_surcharge", "total_amount",
    "congestion_surcharge", "Airport_fee",
]


def _manifest() -> dict:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(
            f"未找到下载清单 {MANIFEST_PATH}，请先执行 python -m ingestion.download")
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def build_ods(months: list[str] | None = None) -> dict:
    manifest = _manifest()
    files = manifest["files"]
    if months:
        files = [f for f in files if f["month"] in months]
    if not files:
        raise RuntimeError("清单中没有可用的数据文件")

    spark = get_spark("-ODS")
    spark.conf.set("spark.sql.sources.partitionOverwriteMode", "dynamic")
    register_dataset(DATASET_ID, DATASET_NAME, TLC_PAGE_URL,
                     description="NYC TLC 官方黄色出租车逐笔行程记录（Parquet）",
                     license_note="NYC Open Data 公开数据，可自由用于分析与展示")

    total_rows = 0
    batches = []
    with TaskRecorder("build_ods", "ods_build", layer="ODS",
                      params={"months": [f["month"] for f in files]}) as task:
        for f in files:
            path = RAW_DIR / f["file_name"]
            if not path.exists():
                raise FileNotFoundError(f"原始文件缺失: {path}")
            df = spark.read.parquet(str(path))
            missing = [c for c in RAW_COLUMNS if c not in df.columns]
            if missing:
                raise ValueError(f"{f['file_name']} 缺少字段: {missing}")
            batch_id = f"batch_{f['month'].replace('-', '')}_{f['sha256'][:8]}"
            rows = df.count()
            span = df.agg(
                F.min("tpep_pickup_datetime").alias("min_pickup"),
                F.max("tpep_pickup_datetime").alias("max_pickup"),
            ).collect()[0]
            ods_df = (
                df.select(*RAW_COLUMNS)
                .withColumn("data_month", F.lit(f["month"]))
                .withColumn("source_file", F.lit(f["file_name"]))
                .withColumn("source_url", F.lit(f["source_url"]))
                .withColumn("batch_id", F.lit(batch_id))
                .withColumn("ingested_at", F.current_timestamp())
            )
            ods_df.write.mode("overwrite").partitionBy("data_month").parquet(
                str(ODS_PATH))
            record_batch(DATASET_ID, f["file_name"], f["source_url"], f["month"],
                         rows, f["size_bytes"], str(ODS_PATH), status="success")
            total_rows += rows
            batches.append({"month": f["month"], "rows": rows,
                            "size_mb": round(f["size_bytes"] / 1e6, 1),
                            "batch_id": batch_id,
                            "min_pickup": str(span["min_pickup"]),
                            "max_pickup": str(span["max_pickup"])})
            log.info("ODS 落地 %s: %d 行", f["month"], rows)
        task.set_counts(input_rows=total_rows, output_rows=total_rows, rejected_rows=0)

    # 校验 ODS 总量
    ods_count = spark.read.parquet(str(ODS_PATH)).count()
    log.info("ODS 总行数（含分区列）= %d", ods_count)
    result = {"table": ODS_TABLE, "path": str(ODS_PATH), "total_rows": total_rows,
              "ods_count": ods_count, "batches": batches}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="构建 ODS 原始数据层")
    parser.add_argument("--months", default="", help="逗号分隔月份，默认全部")
    args = parser.parse_args(argv)
    months = [m.strip() for m in args.months.split(",") if m.strip()] or None
    try:
        build_ods(months)
    finally:
        stop_spark()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
