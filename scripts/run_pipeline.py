"""一键跑通全流程：下载 → 校验 → ODS → DWD → DWS → ADS → SQL → 质量 → （可选）性能。

每一步在独立子进程中执行，保证 SparkSession 资源释放，避免内存累积。
用法：
    python scripts/run_pipeline.py                # 全流程（含数据校验、SQL、质量）
    python scripts/run_pipeline.py --skip-download
    python scripts/run_pipeline.py --with-perf     # 追加 Pandas/PySpark 性能基准
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import DEFAULT_MONTHS, RAW_DIR  # noqa: E402

ENV = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONUTF8": "1"}


def run(title: str, module: str, extra: list[str] | None = None) -> bool:
    cmd = [sys.executable, "-m", module, *(extra or [])]
    print(f"\n{'=' * 70}\n▶ {title}\n{'-' * 70}")
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(ROOT), env=ENV)
    dur = time.perf_counter() - t0
    ok = proc.returncode == 0
    print(f"{'✔' if ok else '✖'} {title} 完成，耗时 {dur:.1f}s，退出碼 {proc.returncode}")
    return ok


def ensure_data() -> bool:
    missing = [m for m in DEFAULT_MONTHS
               if not (RAW_DIR / f"yellow_tripdata_{m}.parquet").exists()]
    if not missing:
        print(f"数据文件已存在，跳过下载（{len(DEFAULT_MONTHS)} 个月）")
        return True
    return run("下载 NYC TLC 数据", "ingestion.download",
               ["--months", ",".join(DEFAULT_MONTHS)])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="城市交通大数据平台全流程")
    parser.add_argument("--skip-download", action="store_true")
    parser.add_argument("--with-perf", action="store_true", help="追加性能基准")
    parser.add_argument("--from", dest="from_stage", default="ods",
                        choices=["ods", "dwd", "dws", "ads", "sql", "quality"])
    args = parser.parse_args(argv)

    stages = []
    if not args.skip_download:
        stages.append(("下载数据", ensure_data))
    stages += [
        ("原始数据校验", lambda: run("原始数据校验", "ingestion.import_data")),
        ("构建 ODS 层", lambda: run("构建 ODS 层", "spark.jobs.build_ods")),
        ("构建 DWD 层", lambda: run("构建 DWD 层", "spark.jobs.build_dwd")),
        ("构建 DWS 层", lambda: run("构建 DWS 层", "spark.jobs.build_dws")),
        ("构建 ADS 层", lambda: run("构建 ADS 层", "spark.jobs.build_ads")),
        ("执行 SQL 分析", lambda: run("执行 SQL 分析", "scripts.run_sql")),
        ("数据质量检查", lambda: run("数据质量检查", "scripts.run_quality")),
    ]
    if args.with_perf:
        stages.append(("性能基准测试", lambda: run("性能基准测试", "scripts.run_performance")))

    order = {"ods": 2, "dwd": 3, "dws": 4, "ads": 5, "sql": 6, "quality": 7}
    start_idx = order[args.from_stage] if not args.skip_download else order[args.from_stage] - 1

    results = []
    for i, (title, fn) in enumerate(stages):
        if i < start_idx:
            continue
        ok = fn()
        results.append((title, ok))
        if not ok:
            print(f"\n!! 阶段「{title}」失败，后续阶段中止。请查看 logs/ 目录定位问题。")
            break

    print("\n" + "=" * 70)
    print("流程执行汇总：")
    for title, ok in results:
        print(f"  {'✔' if ok else '✖'} {title}")
    print("=" * 70)
    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
