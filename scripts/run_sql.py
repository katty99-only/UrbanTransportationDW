"""SQL 分析中心执行器：把 sql/ 下的查询在 Spark SQL 中真实执行并留痕。

- 自动注册数仓各层为临时视图（ODS / DWD / 隔离区 / DWS）
- 解析 SQL 文件头部元数据（@id / @name / @layer / @source / @desc）
- 每条查询结果导出 CSV 到 reports/sql_results，并写入 metadata.sql_results
- 生成 reports/sql_catalog.md 汇总表
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import ADS_DIR, DWD_DIR, DWS_DIR, ODS_DIR, QUARANTINE_DIR, REPORT_DIR, SQL_DIR, SQL_RESULT_DIR  # noqa: E402
from monitoring.task_log import record_sql, TaskRecorder  # noqa: E402
from spark.session import get_spark, stop_spark  # noqa: E402

META_RE = re.compile(r"^-- @(id|name|layer|source|desc):\s*(.*)$", re.M)

VIEWS = {
    "ods_yellow_taxi_trips": ODS_DIR / "ods_yellow_taxi_trips",
    "dwd_trip_detail": DWD_DIR / "dwd_trip_detail",
    "yellow_taxi_rejects": QUARANTINE_DIR / "yellow_taxi_rejects",
    "dws_daily_summary": DWS_DIR / "dws_daily_summary",
    "dws_monthly_summary": DWS_DIR / "dws_monthly_summary",
    "dws_hourly_pattern": DWS_DIR / "dws_hourly_pattern",
    "dws_zone_summary": DWS_DIR / "dws_zone_summary",
    "dws_revenue_summary": DWS_DIR / "dws_revenue_summary",
    "dws_trip_characteristics": DWS_DIR / "dws_trip_characteristics",
    "dws_time_period_summary": DWS_DIR / "dws_time_period_summary",
    "ads_kpi_overview": ADS_DIR / "ads_kpi_overview",
}


def parse_meta(text: str, path: Path) -> dict:
    meta = {k: v.strip() for k, v in META_RE.findall(text)}
    meta.setdefault("id", path.stem.split("_")[0])
    meta.setdefault("name", path.stem)
    meta.setdefault("layer", path.parent.name.upper())
    meta.setdefault("source", "")
    meta.setdefault("desc", "")
    return meta


def collect_sql_files() -> list[Path]:
    files = []
    for layer in ("dwd", "dws"):
        files += sorted((SQL_DIR / layer).glob("A*.sql"))
    return files


def register_views(spark, views: dict[str, Path]) -> list[str]:
    ok = []
    for name, path in views.items():
        if path.exists():
            spark.read.parquet(str(path)).createOrReplaceTempView(name)
            ok.append(name)
    return ok


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="执行 SQL 分析案例")
    parser.add_argument("--only", default="", help="只执行指定编号，如 A01,A02")
    args = parser.parse_args(argv)
    only = {x.strip().upper() for x in args.only.split(",") if x.strip()}

    spark = get_spark("-SQL")
    views = register_views(spark, VIEWS)
    print(f"已注册临时视图 {len(views)} 个: {', '.join(views)}")

    files = collect_sql_files()
    if only:
        files = [f for f in files if f.stem.split("_")[0].upper() in only]
    if not files:
        print("没有找到可执行的 SQL 文件")
        return 1

    records = []
    with TaskRecorder("run_sql_analysis", "sql_analysis", layer="SQL",
                      params={"queries": len(files)}) as task:
        for path in files:
            text = path.read_text(encoding="utf-8")
            meta = parse_meta(text, path)
            sql = "\n".join(l for l in text.splitlines() if not l.strip().startswith("--"))
            t0 = time.perf_counter()
            try:
                df = spark.sql(sql)
                pdf = df.toPandas()
                out = SQL_RESULT_DIR / f"{meta['id']}_{meta['name'].replace('/', '_')}.csv"
                pdf.to_csv(out, index=False, encoding="utf-8-sig")
                dur = time.perf_counter() - t0
                record_sql(meta["id"], meta["name"], meta["layer"], len(pdf), dur, str(out))
                records.append({**meta, "rows": len(pdf), "duration_sec": round(dur, 2),
                                "status": "success"})
                print(f"[{meta['id']}] {meta['name']}: {len(pdf)} 行, {dur:.2f}s")
            except Exception as exc:  # noqa: BLE001
                dur = time.perf_counter() - t0
                record_sql(meta["id"], meta["name"], meta["layer"], 0, dur, "", "failed", str(exc))
                records.append({**meta, "rows": 0, "duration_sec": round(dur, 2),
                                "status": "failed", "error": str(exc)[:200]})
                print(f"[{meta['id']}] {meta['name']}: 执行失败 -> {str(exc)[:200]}")
        task.set_counts(input_rows=len(files), output_rows=len(records))

    # 生成目录
    lines = ["# SQL 分析中心目录", "",
             f"生成时间：{datetime.now():%Y-%m-%d %H:%M}　执行引擎：Spark SQL "
             f"({spark.version}, {spark.sparkContext.master})", "",
             "| 编号 | 查询名称 | 数据层 | 数据来源 | 结果行数 | 耗时(s) | 状态 | 业务含义 |",
             "|---|---|---|---|---|---|---|---|"]
    for r in records:
        lines.append(f"| {r['id']} | {r['name']} | {r['layer']} | {r['source']} | "
                     f"{r['rows']} | {r['duration_sec']} | {r['status']} | {r['desc']} |")
    total = sum(r["duration_sec"] for r in records)
    ok = sum(1 for r in records if r["status"] == "success")
    lines += ["", f"共 {len(records)} 条查询，成功 {ok} 条，总耗时 {total:.1f} 秒。"]
    (REPORT_DIR / "sql_catalog.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSQL 执行完成：{ok}/{len(records)} 成功，总耗时 {total:.1f}s")
    stop_spark()
    return 0 if ok == len(records) else 2


if __name__ == "__main__":
    raise SystemExit(main())
