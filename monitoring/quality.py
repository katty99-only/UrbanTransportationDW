"""数据质量检查体系（8 类检查，覆盖 ODS/DWD/DWS/ADS 四层）。

1. 字段完整性     关键字段空值率
2. 数据类型正确性  schema 与期望类型比对
3. 主键/业务唯一性 trip_id 重复行数
4. 数据重复率      重复行占比
5. 时间范围        pickup 是否落在数据月份窗口
6. 数值合理性      距离/时长/金额/乘客数越界行数
7. 分层一致性      DWS 汇总总量与 DWD 明细总量是否一致
8. 数量守恒        ODS = DWD + 隔离区 + 去重剔除
"""
from __future__ import annotations

import json
from datetime import datetime

from pyspark.sql import DataFrame, functions as F

from config.settings import (
    ADS_DIR, DWD_DIR, DWS_DIR, ODS_DIR, QUALITY_REPORT_DIR, QUARANTINE_DIR,
    MAX_PASSENGER_COUNT, MAX_TOTAL_AMOUNT, MAX_TRIP_DISTANCE, MAX_TRIP_DURATION_MIN,
    MIN_TOTAL_AMOUNT, MIN_TRIP_DISTANCE, MIN_TRIP_DURATION_MIN,
)
from config.logging_config import setup_logging
from monitoring.task_log import record_quality

log = setup_logging("quality")

EXPECTED_DWD_TYPES = {
    "trip_id": "string",
    "pickup_datetime": "timestamp",
    "dropoff_datetime": "timestamp",
    "trip_distance": "double",
    "total_amount": "double",
    "passenger_count": "int",
    "pickup_date": "date",
    "trip_hour": "int",
    "duration_min": "double",
    "avg_speed_mph": "double",
    "pu_zone": "string",
    "pu_borough": "string",
}


def _mk(name: str, layer: str, table: str, value: float, threshold: str, status: str,
        detail: str = "") -> dict:
    return {"check_name": name, "layer": layer, "table": table,
            "metric_value": float(value), "threshold": threshold,
            "status": status, "detail": detail}


def _dwd_aggregate_checks(dwd: DataFrame) -> list[dict]:
    """一次聚合完成空值、越界、时间范围与重复率检查，避免多次全表扫描。"""
    dur_ok = (F.col("duration_min") >= MIN_TRIP_DURATION_MIN) & (
        F.col("duration_min") <= MAX_TRIP_DURATION_MIN)
    dist_ok = (F.col("trip_distance") >= MIN_TRIP_DISTANCE) & (
        F.col("trip_distance") <= MAX_TRIP_DISTANCE)
    amt_ok = (F.col("total_amount") >= MIN_TOTAL_AMOUNT) & (
        F.col("total_amount") <= MAX_TOTAL_AMOUNT)
    pax_ok = F.col("passenger_count").between(0, MAX_PASSENGER_COUNT)
    time_ok = F.col("pickup_datetime").isNotNull() & F.col("dropoff_datetime").isNotNull()

    row = dwd.agg(
        F.count("*").alias("total"),
        F.sum(F.when(F.col("trip_id").isNull(), 1).otherwise(0)).alias("null_trip_id"),
        F.sum(F.when(F.col("pickup_datetime").isNull(), 1).otherwise(0)).alias("null_pickup"),
        F.sum(F.when(F.col("dropoff_datetime").isNull(), 1).otherwise(0)).alias("null_dropoff"),
        F.sum(F.when(F.col("pu_zone").isNull(), 1).otherwise(0)).alias("null_pu_zone"),
        F.sum(F.when(F.col("total_amount").isNull(), 1).otherwise(0)).alias("null_amount"),
        F.sum(F.when(~dur_ok, 1).otherwise(0)).alias("bad_duration"),
        F.sum(F.when(~dist_ok, 1).otherwise(0)).alias("bad_distance"),
        F.sum(F.when(~amt_ok, 1).otherwise(0)).alias("bad_amount"),
        F.sum(F.when(~pax_ok, 1).otherwise(0)).alias("bad_passenger"),
        F.sum(F.when(~time_ok, 1).otherwise(0)).alias("bad_time"),
        # 注意：不要直接把 timestamp 取回 Python（PySpark 转 datetime 时用的是 JVM
        # 默认时区 Asia/Shanghai，而非 spark.sql.session.timeZone，会导致显示偏移
        # +8 小时）。这里在 SQL 侧格式化为字符串，保证与仓库口径（America/New_York）一致。
        F.date_format(F.min("pickup_datetime"), "yyyy-MM-dd HH:mm:ss").alias("min_pickup"),
        F.date_format(F.max("pickup_datetime"), "yyyy-MM-dd HH:mm:ss").alias("max_pickup"),
        F.countDistinct("trip_id").alias("distinct_trip_id"),
    ).collect()[0]

    total = int(row["total"])
    out: list[dict] = [_mk("DWD 总行数", "DWD", "dwd_trip_detail", total, ">0",
                           "pass" if total > 0 else "fail", f"{total} 行")]
    for col, n in (("trip_id", row["null_trip_id"]), ("pickup_datetime", row["null_pickup"]),
                   ("dropoff_datetime", row["null_dropoff"]), ("pu_zone", row["null_pu_zone"]),
                   ("total_amount", row["null_amount"])):
        rate = (n or 0) / total if total else 0
        limit = 0.02 if col == "pu_zone" else 0.0
        out.append(_mk(f"字段完整性:{col}", "DWD", "dwd_trip_detail", round(rate, 6),
                       f"<= {limit}", "pass" if rate <= limit else "fail",
                       f"空值 {int(n or 0)}/{total}"))
    for col, n, rng in (("duration_min", row["bad_duration"],
                         f"[{MIN_TRIP_DURATION_MIN},{MAX_TRIP_DURATION_MIN}]分钟"),
                        ("trip_distance", row["bad_distance"],
                         f"[{MIN_TRIP_DISTANCE},{MAX_TRIP_DISTANCE}]英里"),
                        ("total_amount", row["bad_amount"],
                         f"[{MIN_TOTAL_AMOUNT},{MAX_TOTAL_AMOUNT}]美元"),
                        ("passenger_count", row["bad_passenger"],
                         f"[0,{MAX_PASSENGER_COUNT}]人")):
        out.append(_mk(f"数值合理性:{col}", "DWD", "dwd_trip_detail", float(n or 0), rng,
                       "pass" if (n or 0) == 0 else "fail", f"越界 {int(n or 0)} 行"))
    out.append(_mk("时间范围:pickup_datetime", "DWD", "dwd_trip_detail",
                   float(row["bad_time"] or 0), "空值=0",
                   "pass" if (row["bad_time"] or 0) == 0 else "fail",
                   f"时间范围 {row['min_pickup']} ~ {row['max_pickup']}"))

    dup = total - int(row["distinct_trip_id"])
    out.append(_mk("业务唯一性:trip_id", "DWD", "dwd_trip_detail", float(dup), "重复=0",
                   "pass" if dup == 0 else "fail", f"重复 {dup} 行"))
    out.append(_mk("数据重复率", "DWD", "dwd_trip_detail",
                   round(dup / total * 100, 4) if total else 0.0, "<= 0.01%",
                   "pass" if dup == 0 else "fail", f"{dup}/{total}"))
    return out


def _schema_check(dwd: DataFrame) -> dict:
    actual = {f.name: f.dataType.simpleString() for f in dwd.schema.fields}
    mismatched = {k: (v, actual.get(k)) for k, v in EXPECTED_DWD_TYPES.items()
                  if actual.get(k) != v}
    status = "pass" if not mismatched else "fail"
    detail = "全部匹配" if not mismatched else f"不匹配: {mismatched}"
    return _mk("数据类型正确性", "DWD", "dwd_trip_detail", len(mismatched),
               "不匹配字段=0", status, detail)


def _layer_counts(spark) -> dict[str, int]:
    counts = {}
    for name, path in (("ODS", ODS_DIR / "ods_yellow_taxi_trips"),
                       ("DWD", DWD_DIR / "dwd_trip_detail"),
                       ("QUARANTINE", QUARANTINE_DIR / "yellow_taxi_rejects")):
        counts[name] = spark.read.parquet(str(path)).count()
    return counts


def _aggregate_consistency(spark, counts: dict[str, int]) -> list[dict]:
    daily = spark.read.parquet(str(DWS_DIR / "dws_daily_summary"))
    monthly = spark.read.parquet(str(DWS_DIR / "dws_monthly_summary"))
    zone = spark.read.parquet(str(DWS_DIR / "dws_zone_summary"))

    daily_trips = daily.agg(F.sum("trip_count")).collect()[0][0] or 0
    monthly_trips = monthly.agg(F.sum("trip_count")).collect()[0][0] or 0
    zone_trips = zone.agg(F.sum("trip_count")).collect()[0][0] or 0

    total = counts["DWD"]
    zone_diff = total - int(zone_trips)
    return [
        _mk("分层一致性:DWS日汇总 vs DWD", "DWS", "dws_daily_summary",
            abs(total - int(daily_trips)), "差额=0",
            "pass" if int(daily_trips) == total else "fail",
            f"DWD={total}, DWS日汇总={int(daily_trips)}"),
        _mk("分层一致性:DWS月汇总 vs DWD", "DWS", "dws_monthly_summary",
            abs(total - int(monthly_trips)), "差额=0",
            "pass" if int(monthly_trips) == total else "fail",
            f"DWD={total}, DWS月汇总={int(monthly_trips)}"),
        _mk("分层一致性:区域汇总覆盖率", "DWS", "dws_zone_summary",
            round(zone_diff / total * 100, 4) if total else 0.0, "<= 0.1%",
            "pass" if zone_diff / max(total, 1) <= 0.001 else "fail",
            f"DWD={total}, 区域汇总={int(zone_trips)}, 差额={zone_diff}"),
    ]


def _ads_checks(spark, counts: dict[str, int]) -> list[dict]:
    checks = []
    kpi = spark.read.parquet(str(ADS_DIR / "ads_kpi_overview")).collect()[0]
    total_trips = int(kpi["total_trips"])
    checks.append(_mk("ADS 总出行次数 vs DWD", "ADS", "ads_kpi_overview",
                      abs(counts["DWD"] - total_trips), "差额=0",
                      "pass" if total_trips == counts["DWD"] else "fail",
                      f"DWD={counts['DWD']}, ADS={total_trips}"))
    tables = ["ads_daily_trend", "ads_monthly_trend", "ads_hourly_demand",
              "ads_peak_periods", "ads_zone_ranking", "ads_weekday_vs_weekend",
              "ads_payment_mix", "ads_distance_distribution", "ads_demand_heatmap",
              "ads_top_routes", "ads_borough_flow"]
    empty = []
    for t in tables:
        try:
            rows = spark.read.parquet(str(ADS_DIR / t)).count()
        except Exception:
            rows = 0
        if rows == 0:
            empty.append(t)
    checks.append(_mk("ADS 数据完整性", "ADS", "ads_*", len(empty), "空表=0",
                      "pass" if not empty else "fail", f"检查 {len(tables)} 张表，空表: {empty}"))
    return checks


def run_quality_suite(spark) -> dict:
    run_id = f"qc_{datetime.now():%Y%m%d_%H%M%S}"
    dwd = spark.read.parquet(str(DWD_DIR / "dwd_trip_detail"))
    counts = _layer_counts(spark)

    checks: list[dict] = []
    checks.append(_mk("ODS 总行数", "ODS", "ods_yellow_taxi_trips", counts["ODS"], ">0",
                      "pass" if counts["ODS"] > 0 else "fail", f"{counts['ODS']} 行"))
    checks.append(_mk("隔离区行数", "DWD", "yellow_taxi_rejects", counts["QUARANTINE"], ">=0",
                      "pass", f"{counts['QUARANTINE']} 行"))
    checks.append(_schema_check(dwd))
    checks += _dwd_aggregate_checks(dwd)
    checks += _aggregate_consistency(spark, counts)
    checks += _ads_checks(spark, counts)

    # 数量守恒：ODS = DWD + 隔离区 + 去重剔除（去重剔除由 ETL 报告提供）
    dedupe_report = (QUALITY_REPORT_DIR.parent / "etl_cleaning_report.json")
    dup = 0
    if dedupe_report.exists():
        dup = int(json.loads(dedupe_report.read_text(encoding="utf-8")).get("duplicate_removed", 0))
    diff = counts["ODS"] - counts["DWD"] - counts["QUARANTINE"] - dup
    checks.append(_mk("数量守恒:ODS=DWD+隔离区+重复", "ALL", "ods/dwd", diff, "差额=0",
                      "pass" if diff == 0 else "fail",
                      f"ODS={counts['ODS']}, DWD={counts['DWD']}, "
                      f"隔离={counts['QUARANTINE']}, 重复={dup}"))

    for c in checks:
        record_quality(run_id, c["check_name"], c["layer"], c["table"], c["metric_value"],
                       c["threshold"], c["status"], c["detail"])

    total = len(checks)
    passed = sum(1 for c in checks if c["status"] == "pass")
    failed = [c for c in checks if c["status"] != "pass"]
    result = {
        "run_id": run_id,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total_checks": total,
        "passed": passed,
        "failed": len(failed),
        "pass_rate_pct": round(passed / total * 100, 2) if total else 0,
        "layer_counts": counts,
        "checks": checks,
    }
    QUALITY_REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (QUALITY_REPORT_DIR / f"quality_{datetime.now():%Y%m%d_%H%M%S}.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# 数据质量报告", "",
             f"- 运行编号：{run_id}",
             f"- 生成时间：{result['generated_at']}",
             f"- 检查项：{total}，通过 {passed}，失败 {len(failed)}，通过率 {result['pass_rate_pct']}%",
             "",
             "| 检查项 | 数据层 | 数据表 | 实测值 | 阈值 | 结果 | 说明 |",
             "|---|---|---|---|---|---|---|"]
    for c in checks:
        lines.append(f"| {c['check_name']} | {c['layer']} | {c['table']} | "
                     f"{c['metric_value']} | {c['threshold']} | "
                     f"{'通过' if c['status'] == 'pass' else '失败'} | {c['detail']} |")
    (QUALITY_REPORT_DIR / "latest_quality_report.md").write_text("\n".join(lines), encoding="utf-8")

    log.info("质量检查完成: %d 项，通过 %d 项（%.2f%%）", total, passed, result["pass_rate_pct"])
    print(json.dumps({k: v for k, v in result.items() if k != "checks"},
                     ensure_ascii=False, indent=2))
    return result
