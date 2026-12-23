"""项目初始化：目录、元数据库、环境自检（可重复执行，不覆盖已有数据）。"""
from __future__ import annotations

import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import (  # noqa: E402
    ADS_DIR, DATABASE_URL, DWD_DIR, DWS_DIR, ODS_DIR, PROJECT_ROOT, QUARANTINE_DIR, RAW_DIR,
)
from monitoring.task_log import init_metadata_db, list_serving_tables  # noqa: E402


def main() -> int:
    print(f"项目根目录: {PROJECT_ROOT}")
    print(f"Python: {sys.version.split()[0]} | 系统: {platform.system()} {platform.version()}")
    print(f"数据库: {DATABASE_URL}")

    for d in (RAW_DIR, ODS_DIR, DWD_DIR, DWS_DIR, ADS_DIR, QUARANTINE_DIR):
        d.mkdir(parents=True, exist_ok=True)
    init_metadata_db()
    print("目录结构就绪")
    print(f"服务层已有表: {len(list_serving_tables(''))} 张")

    raw_files = list(RAW_DIR.glob("*.parquet"))
    print(f"原始数据文件: {len(raw_files)} 个，合计 "
          f"{sum(f.stat().st_size for f in raw_files) / 1e6:.1f} MB")
    print("初始化完成。下一步：python -m ingestion.download 或 python scripts/run_pipeline.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
