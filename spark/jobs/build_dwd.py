"""DWD 明细层构建：清洗 → 异常隔离 → 去重 → 派生 → 分区写入。

输出：
- data/dwd/dwd_trip_detail/data_month=YYYY-MM/*.parquet  清洗后的明细
- data/quarantine/yellow_taxi_rejects/data_month=YYYY-MM/  异常明细（带原因，不删除）
- reports/etl_cleaning_report.json                        清洗统计报告
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime

from pyspark.sql import functions as F

from config.settings import DWD_DIR, QUARANTINE_DIR, RAW_DIR, REPORT_DIR
from config.logging_config import setup_logging
from etl.clean import (
    DEDUPE_KEY, REJECT_REASONS, flag_null_columns, normalize_types,
    reject_summary, tag_rejects,
)
from etl.transform import enrich, read_zone_lookup
from etl.validate import count_conservation
from monitoring.task_log import TaskRecorder, record_quality
from spark.jobs.build_ods import ODS_PATH, ODS_TABLE, RAW_COLUMNS
from spark.session import get_spark, stop_spark

log = setup_logging("dwd")

DWD_TABLE = "dwd_trip_detail"
DWD_PATH = DWD_DIR / DWD_TABLE
QUARANTINE_TABLE = "yellow_taxi_rejects"
QUARANTINE_PATH = QUARANTINE_DIR / QUARANTINE_TABLE


def build_dwd(write: bool = True) -> dict:
    spark = get_spark("-DWD")
    spark.conf.set("spark.sql.sources.partitionOverwriteMode", "dynamic")

    ods = spark.read.parquet(str(ODS_PATH))
    zone_df = read_zone_lookup(spark, str(RAW_DIR / "taxi_zone_lookup.csv"))

    with TaskRecorder("build_dwd", "dwd_build", layer="DWD",
                      params={"dedupe_key": DEDUPE_KEY}) as task:
        total_raw = ods.count()
        typed = normalize_types(ods)
        tagged = tag_rejects(typed)
        tagged.cache()

        reasons = reject_summary(tagged)
        rejected = sum(reasons.values())
        valid_count = total_raw - rejected

        valid = tagged.filter(F.col("reject_reason").isNull()).drop("reject_reason")
        # 去重：仅计算去重后数量，避免重复清晰
        deduped = valid.dropDuplicates(DEDUPE_KEY)
        dwd_count = deduped.count()
        dup_removed = valid_count - dwd_count

        null_counts = flag_null_columns(tagged, ["PULocationID", "DOLocationID",
                                                 "tpep_pickup_datetime", "total_amount",
                                                 "passenger_count", "trip_distance"])

        dwd = enrich(deduped, zone_df)
        if write:
            dwd.write.mode("overwrite").partitionBy("data_month").parquet(str(DWD_PATH))

        quarantine = tagged.filter(F.col("reject_reason").isNotNull()).select(
            "data_month", *RAW_COLUMNS, "reject_reason",
            F.current_timestamp().alias("quarantined_at"),
        )
        if write:
            quarantine.write.mode("overwrite").partitionBy("data_month") \
                .parquet(str(QUARANTINE_PATH))

        tagged.unpersist()
        task.set_counts(input_rows=total_raw, output_rows=dwd_count,
                        rejected_rows=rejected + dup_removed)

    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "input_rows": total_raw,
        "valid_after_rules": valid_count,
        "rejected_rows": rejected,
        "duplicate_removed": dup_removed,
        "output_rows": dwd_count,
        "reject_rate_pct": round(rejected / total_raw * 100, 3) if total_raw else 0,
        "duplicate_rate_pct": round(dup_removed / max(valid_count, 1) * 100, 3),
        "pass_rate_pct": round(dwd_count / total_raw * 100, 3) if total_raw else 0,
        "reject_reasons": {k: {"count": v, "label": REJECT_REASONS.get(k, k),
                               "share_pct": round(v / total_raw * 100, 3)}
                           for k, v in sorted(reasons.items(), key=lambda x: -x[1])},
        "raw_null_counts": null_counts,
        "rules": list(REJECT_REASONS.keys()),
    }
    out = REPORT_DIR / "etl_cleaning_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("DWD 完成: 输入 %d 行 → 输出 %d 行，异常 %d 行（%.2f%%），重复 %d 行",
             total_raw, dwd_count, rejected, report["reject_rate_pct"], dup_removed)

    conservation = count_conservation(total_raw, dwd_count, rejected, dup_removed)
    record_quality("etl_run", conservation["check_name"], conservation["layer"],
                   conservation["table"], conservation["metric_value"],
                   conservation["threshold"], conservation["status"], conservation["detail"])

    result = {"table": DWD_TABLE, "path": str(DWD_PATH), "rows": dwd_count,
              "report": report, "conservation": conservation}
    print(json.dumps({k: v for k, v in result.items() if k != "report"},
                     ensure_ascii=False, indent=2))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="构建 DWD 明细层")
    parser.add_argument("--no-write", action="store_true", help="仅计算不落盘（调试用）")
    args = parser.parse_args(argv)
    try:
        build_dwd(write=not args.no_write)
    finally:
        stop_spark()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
