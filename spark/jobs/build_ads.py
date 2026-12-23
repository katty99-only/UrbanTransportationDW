"""ADS 应用层构建：执行 sql/ads/ 下的应用层 SQL，落地 Parquet 并写入服务层数据库。

数据流：DWS（及必要的 DWD 明细）→ ADS → SQLite 指标服务表 → Streamlit 看板。
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime

from config.settings import ADS_DIR, DWD_DIR, DWS_DIR, REPORT_DIR, SQL_DIR
from config.logging_config import setup_logging
from monitoring.task_log import TaskRecorder, write_serving_table
from spark.session import get_spark, stop_spark

log = setup_logging("ads")

NAME_RE = re.compile(r"^\d+_(.+)$")

DWS_VIEWS = [
    "dws_daily_summary", "dws_monthly_summary", "dws_hourly_pattern",
    "dws_zone_summary", "dws_revenue_summary", "dws_trip_characteristics",
    "dws_time_period_summary",
]


def build_ads() -> dict:
    spark = get_spark("-ADS")
    for name in DWS_VIEWS:
        spark.read.parquet(str(DWS_DIR / name)).createOrReplaceTempView(name)
    spark.read.parquet(str(DWD_DIR / "dwd_trip_detail")).createOrReplaceTempView("dwd_trip_detail")

    files = sorted((SQL_DIR / "ads").glob("*.sql"))
    if not files:
        raise RuntimeError("sql/ads 下没有 ADS 构建 SQL")

    results = []
    with TaskRecorder("build_ads", "ads_build", layer="ADS",
                      params={"sql_files": [f.name for f in files]}) as task:
        for f in files:
            m = NAME_RE.match(f.stem)
            table = m.group(1) if m else f.stem
            sql = "\n".join(l for l in f.read_text(encoding="utf-8").splitlines()
                            if not l.strip().startswith("--"))
            df = spark.sql(sql)
            df.coalesce(1).write.mode("overwrite").parquet(str(ADS_DIR / table))
            pdf = df.toPandas()
            rows = write_serving_table(pdf, table)
            results.append({"table": table, "rows": rows, "sql_file": f.name})
            log.info("ADS 表 %s 完成: %d 行", table, rows)
        task.set_counts(output_rows=sum(r["rows"] for r in results))

    report = {"generated_at": datetime.now().isoformat(timespec="seconds"),
              "tables": results, "total_rows": sum(r["rows"] for r in results)}
    (REPORT_DIR / "ads_build_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="构建 ADS 应用层").parse_args(argv)
    try:
        build_ads()
    finally:
        stop_spark()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
