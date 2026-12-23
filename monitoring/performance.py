"""性能基准：同一业务聚合在 Pandas 与 PySpark 上的真实耗时与内存对比。

聚合口径（两引擎完全一致）：
    按上车小时分组，统计 (行程量, 营收总额, 平均行程距离)

测量方式：
- 耗时：wall clock，含数据读取 + 聚合 + 结果拉取（不含 SparkSession 启动，单独记录）
- 内存：psutil 采样当前进程及其子进程（Spark 本地模式的 JVM 是子进程）RSS 峰值
- 一致性：对比两引擎的行数合计，必须完全一致才算通过
"""
from __future__ import annotations

import gc
import json
import threading
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import psutil

from config.settings import PERFORMANCE_REPORT_DIR, RAW_DIR
from config.logging_config import setup_logging
from monitoring.task_log import record_performance

log = setup_logging("performance")

COLUMNS = ["tpep_pickup_datetime", "total_amount", "trip_distance"]
SCALES = {
    "1_month": ["2024-01"],
    "3_months": ["2024-01", "2024-02", "2024-03"],
}
REPEATS = 3


class PeakMemory:
    """后台线程采样进程树 RSS 峰值。"""

    def __init__(self, interval: float = 0.15):
        self.interval = interval
        self.peak = 0
        self._stop = threading.Event()
        self._thread: threading.Process | None = None
        self._proc = psutil.Process()

    def _loop(self) -> None:
        while not self._stop.is_set():
            rss = self._proc.memory_info().rss
            try:
                for child in self._proc.children(recursive=True):
                    rss += child.memory_info().rss
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            self.peak = max(self.peak, rss)
            time.sleep(self.interval)

    def __enter__(self) -> "PeakMemory":
        self.peak = 0
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=1)


def _files(months: list[str]) -> list[Path]:
    return [RAW_DIR / f"yellow_tripdata_{m}.parquet" for m in months]


def run_pandas(months: list[str]) -> tuple[float, float, int]:
    frames = [pd.read_parquet(f, columns=COLUMNS) for f in _files(months)]
    df = pd.concat(frames, ignore_index=True)
    df["trip_hour"] = df["tpep_pickup_datetime"].dt.hour
    agg = df.groupby("trip_hour").agg(
        trip_count=("total_amount", "size"),
        revenue=("total_amount", "sum"),
        avg_distance=("trip_distance", "mean"),
    ).reset_index()
    return agg


def run_pyspark(spark, months: list[str]) -> tuple[float, float, int, float]:
    from pyspark.sql import functions as F

    t0 = time.perf_counter()
    df = spark.read.parquet(*[str(f) for f in _files(months)]).select(
        "tpep_pickup_datetime", "total_amount", "trip_distance")
    agg = (df.withColumn("trip_hour", F.hour("tpep_pickup_datetime"))
           .groupBy("trip_hour")
           .agg(F.count("*").alias("trip_count"),
                F.sum("total_amount").alias("revenue"),
                F.avg("trip_distance").alias("avg_distance"))
           .orderBy("trip_hour"))
    rows = agg.collect()
    dur = time.perf_counter() - t0
    total = sum(r["trip_count"] for r in rows)
    return rows, dur, total, 0.0


def benchmark() -> dict:
    results = []
    # 第一步：Pandas（不启动 Spark，避免 JVM 内存干扰）
    pandas_totals: dict[str, int] = {}
    for scale, months in SCALES.items():
        for i in range(1, REPEATS + 1):
            try:
                with PeakMemory() as mem:
                    t0 = time.perf_counter()
                    agg = run_pandas(months)
                    dur = time.perf_counter() - t0
                total = int(agg["trip_count"].sum())
                pandas_totals[scale] = total
                record_performance("pandas", f"hourly_agg_{scale}", total, dur, mem.peak,
                                   i, "单机 Pandas 内存计算")
                results.append({"engine": "pandas", "scale": scale, "repeat": i,
                                "rows": total, "duration_sec": round(dur, 2),
                                "peak_memory_mb": round(mem.peak / 2 ** 20, 1),
                                "status": "success"})
                log.info("Pandas %s 第 %d 次: %.2fs, %d 行, 峰值 %.0f MB",
                         scale, i, dur, total, mem.peak / 2 ** 20)
                del agg
                gc.collect()
            except Exception as exc:  # noqa: BLE001
                record_performance("pandas", f"hourly_agg_{scale}", 0, 0, 0, i, f"失败: {exc}")
                results.append({"engine": "pandas", "scale": scale, "repeat": i, "rows": 0,
                                "duration_sec": 0, "peak_memory_mb": 0,
                                "status": f"failed: {exc}"})
                log.warning("Pandas %s 失败: %s", scale, exc)

    # 第二步：PySpark
    from spark.session import get_spark, stop_spark
    t_start = time.perf_counter()
    spark = get_spark("-perf")
    startup = time.perf_counter() - t_start
    spark_totals: dict[str, int] = {}
    for scale, months in SCALES.items():
        for i in range(1, REPEATS + 1):
            with PeakMemory() as mem:
                rows, dur, total, _ = run_pyspark(spark, months)
            spark_totals[scale] = total
            record_performance("pyspark", f"hourly_agg_{scale}", total, dur, mem.peak, i,
                               f"local[4] driver 2g；session 启动 {startup:.1f}s（不计入本次耗时）")
            results.append({"engine": "pyspark", "scale": scale, "repeat": i,
                            "rows": total, "duration_sec": round(dur, 2),
                            "peak_memory_mb": round(mem.peak / 2 ** 20, 1),
                            "status": "success"})
            log.info("PySpark %s 第 %d 次: %.2fs, %d 行, 进程树峰值 %.0f MB",
                     scale, i, dur, total, mem.peak / 2 ** 20)
    stop_spark()

    consistency = {}
    for scale in SCALES:
        p = pandas_totals.get(scale)
        s = spark_totals.get(scale)
        consistency[scale] = {"pandas_rows": p, "pyspark_rows": s,
                              "consistent": p == s if p and s else None}

    summary = {}
    for scale in SCALES:
        p_rows = [r for r in results if r["engine"] == "pandas" and r["scale"] == scale
                  and r["status"] == "success"]
        s_rows = [r for r in results if r["engine"] == "pyspark" and r["scale"] == scale
                  and r["status"] == "success"]
        if p_rows and s_rows:
            p_avg = sum(r["duration_sec"] for r in p_rows) / len(p_rows)
            s_avg = sum(r["duration_sec"] for r in s_rows) / len(s_rows)
            summary[scale] = {
                "pandas_avg_sec": round(p_avg, 2),
                "pyspark_avg_sec": round(s_avg, 2),
                "ratio_pyspark_over_pandas": round(s_avg / p_avg, 2),
                "pandas_peak_mb": max(r["peak_memory_mb"] for r in p_rows),
                "pyspark_peak_mb": max(r["peak_memory_mb"] for r in s_rows),
            }

    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "repeat": REPEATS,
        "spark_session_startup_sec": round(startup, 2),
        "hardware": "i5-1240P / 16 线程 / 15.7 GB RAM / Windows 11",
        "spark_config": "local[4], driver 2g, shuffle partitions 8, AQE on",
        "files": [str(f.name) for f in _files(SCALES["3_months"])],
        "raw_results": results,
        "consistency": consistency,
        "summary": summary,
    }
    PERFORMANCE_REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (PERFORMANCE_REPORT_DIR / "performance_benchmark.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("性能基准完成: %s", json.dumps(summary, ensure_ascii=False))
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    benchmark()
