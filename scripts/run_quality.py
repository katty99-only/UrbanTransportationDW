"""执行数据质量检查并生成报告（Spark 真实扫描）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from monitoring.quality import run_quality_suite  # noqa: E402
from spark.session import get_spark, stop_spark  # noqa: E402


def main() -> int:
    spark = get_spark("-quality")
    try:
        result = run_quality_suite(spark)
    finally:
        stop_spark()
    return 0 if result["failed"] == 0 else 3


if __name__ == "__main__":
    raise SystemExit(main())
