"""数据校验：清洗结果一致性、分层数量守恒、关键字段完整性。

每个校验函数返回统一结构：
{"check_name": str, "layer": str, "table": str, "metric_value": float,
 "threshold": str, "status": "pass"/"warn"/"fail", "detail": str}
"""
from __future__ import annotations

from typing import Any

from pyspark.sql import DataFrame, functions as F


def _mk(name: str, layer: str, table: str, value: float, threshold: str,
        status: str, detail: str = "") -> dict[str, Any]:
    return {"check_name": name, "layer": layer, "table": table,
            "metric_value": float(value), "threshold": threshold,
            "status": status, "detail": detail}


def count_conservation(ods_rows: int, dwd_rows: int, rejected_rows: int,
                       duplicated_rows: int, table: str = "dwd_trip_detail") -> dict[str, Any]:
    """ODS 行数 = DWD 行数 + 隔离区行数 + 重复剔除行数，允许 0 误差。"""
    diff = ods_rows - (dwd_rows + rejected_rows + duplicated_rows)
    status = "pass" if diff == 0 else "fail"
    detail = (f"ODS={ods_rows}, DWD={dwd_rows}, 隔离={rejected_rows}, "
              f"重复={duplicated_rows}, 差额={diff}")
    return _mk("分层数量守恒", "DWD", table, diff, "差额=0", status, detail)


def null_rate_check(df: DataFrame, column: str, layer: str, table: str,
                    max_rate: float = 0.0) -> dict[str, Any]:
    total = df.count()
    nulls = df.filter(F.col(column).isNull()).count()
    rate = nulls / total if total else 0.0
    status = "pass" if rate <= max_rate else "fail"
    return _mk(f"字段完整性:{column}", layer, table, round(rate, 6),
               f"<= {max_rate}", status, f"空值 {nulls}/{total}")


def uniqueness_check(df: DataFrame, column: str, layer: str, table: str) -> dict[str, Any]:
    total = df.count()
    distinct = df.select(column).distinct().count()
    dup = total - distinct
    status = "pass" if dup == 0 else "fail"
    return _mk(f"业务唯一性:{column}", layer, table, float(dup), "重复=0", status,
               f"重复 {dup} 行")


def range_check(df: DataFrame, column: str, lo: float, hi: float, layer: str,
                table: str) -> dict[str, Any]:
    out_of_range = df.filter((F.col(column) < lo) | (F.col(column) > hi)).count()
    status = "pass" if out_of_range == 0 else "fail"
    return _mk(f"数值合理性:{column}", layer, table, float(out_of_range),
               f"[{lo}, {hi}]", status, f"越界 {out_of_range} 行")


def time_range_check(df: DataFrame, column: str, start: str, end: str, layer: str,
                     table: str) -> dict[str, Any]:
    out = df.filter((F.col(column) < F.lit(start)) | (F.col(column) >= F.lit(end))).count()
    status = "pass" if out == 0 else "fail"
    return _mk(f"时间范围:{column}", layer, table, float(out), f"[{start}, {end})",
               status, f"越界 {out} 行")


def dwd_checks(dwd: DataFrame, month_window: tuple[str, str]) -> list[dict[str, Any]]:
    return [
        uniqueness_check(dwd, "trip_id", "DWD", "dwd_trip_detail"),
        null_rate_check(dwd, "pu_zone", "DWD", "dwd_trip_detail", max_rate=0.02),
        range_check(dwd, "duration_min", 0.5, 1440.0, "DWD", "dwd_trip_detail"),
        range_check(dwd, "trip_distance", 0.1, 100.0, "DWD", "dwd_trip_detail"),
        range_check(dwd, "total_amount", 0.0, 1000.0, "DWD", "dwd_trip_detail"),
        range_check(dwd, "passenger_count", 0.0, 6.0, "DWD", "dwd_trip_detail"),
        time_range_check(dwd, "pickup_datetime", month_window[0], month_window[1],
                         "DWD", "dwd_trip_detail"),
    ]
