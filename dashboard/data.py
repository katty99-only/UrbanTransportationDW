"""看板数据访问层：元数据库查询 + Parquet 元信息读取。"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from config.settings import (
    ADS_DIR, DWD_DIR, DWS_DIR, ODS_DIR, QUALITY_REPORT_DIR, RAW_DIR, REPORT_DIR,
    QUARANTINE_DIR,
)
from monitoring.task_log import fetch_df


def datasets() -> pd.DataFrame:
    return fetch_df("SELECT * FROM dataset_registry ORDER BY registered_at")


def batches() -> pd.DataFrame:
    return fetch_df("SELECT * FROM ingest_batches ORDER BY ingested_at DESC")


def tasks(task_type: str | None = None) -> pd.DataFrame:
    if task_type:
        return fetch_df("SELECT * FROM task_log WHERE task_type = :t ORDER BY start_time DESC",
                        {"t": task_type})
    return fetch_df("SELECT * FROM task_log ORDER BY start_time DESC")


def task_summary() -> pd.DataFrame:
    return fetch_df("""
        SELECT task_type, COUNT(*) AS runs,
               SUM(CASE WHEN status='success' THEN 1 ELSE 0 END) AS success_runs,
               SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END) AS failed_runs,
               ROUND(AVG(duration_sec), 2) AS avg_duration_sec,
               MAX(start_time) AS last_run
        FROM task_log GROUP BY task_type ORDER BY runs DESC""")


def quality_results() -> pd.DataFrame:
    return fetch_df("""SELECT * FROM quality_results
                       WHERE run_id = (SELECT run_id FROM quality_results
                                       ORDER BY checked_at DESC LIMIT 1)
                       ORDER BY layer, check_name""")


def quality_runs() -> pd.DataFrame:
    return fetch_df("""SELECT run_id, MAX(checked_at) AS checked_at, COUNT(*) AS checks,
                              SUM(CASE WHEN status='pass' THEN 1 ELSE 0 END) AS passed
                       FROM quality_results GROUP BY run_id ORDER BY checked_at DESC""")


def sql_results() -> pd.DataFrame:
    """每个查询只取最近一次执行记录，避免重复运行导致清单翻倍。"""
    return fetch_df("""
        SELECT s.* FROM sql_results s
        JOIN (SELECT query_id, MAX(executed_at) AS last_at FROM sql_results
              GROUP BY query_id) t
          ON s.query_id = t.query_id AND s.executed_at = t.last_at
        ORDER BY s.layer, s.query_id""")


def sql_result_csv(query_id: str) -> pd.DataFrame:
    rows = fetch_df("""SELECT output_path FROM sql_results
                       WHERE query_id = :q AND status='success'
                       ORDER BY executed_at DESC LIMIT 1""", {"q": query_id})
    if rows.empty:
        return pd.DataFrame()
    path = Path(rows.iloc[0]["output_path"])
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def performance() -> pd.DataFrame:
    return fetch_df("SELECT * FROM performance_results ORDER BY measured_at DESC")


def raw_manifest() -> dict:
    path = RAW_DIR / "_manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def raw_validation() -> dict:
    path = REPORT_DIR / "raw_validation.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def etl_report() -> dict:
    path = REPORT_DIR / "etl_cleaning_report.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def quality_report_files() -> list[Path]:
    return sorted(QUALITY_REPORT_DIR.glob("quality_*.json"))


def layer_inventory() -> pd.DataFrame:
    """扫描四层 Parquet 目录，统计文件数、大小与行数（来自 Parquet 元数据，不读全量）。"""
    layers = {"ODS": ODS_DIR, "DWD": DWD_DIR, "DWS": DWS_DIR, "ADS": ADS_DIR,
              "隔离区": QUARANTINE_DIR}
    rows = []
    for layer, root in layers.items():
        if not root.exists():
            continue
        for table_dir in sorted(root.iterdir()):
            if not table_dir.is_dir():
                continue
            files = list(table_dir.rglob("*.parquet"))
            if not files:
                continue
            total_rows = 0
            total_size = 0
            for f in files:
                try:
                    total_rows += pq.ParquetFile(f).metadata.num_rows
                    total_size += f.stat().st_size
                except Exception:
                    continue
            partitions = sorted({p.parent.name for p in files if "=" in p.parent.name})
            rows.append({
                "layer": layer,
                "table": table_dir.name,
                "files": len(files),
                "rows": total_rows,
                "size_mb": round(total_size / 1e6, 2),
                "partitions": len(partitions),
                "partition_keys": ", ".join(partitions[:3]) + ("…" if len(partitions) > 3 else ""),
            })
    return pd.DataFrame(rows)


def table_schema(table: str) -> pd.DataFrame:
    candidates = [ODS_DIR / table, DWD_DIR / table, DWS_DIR / table, ADS_DIR / table,
                  QUARANTINE_DIR / table]
    for c in candidates:
        if c.exists():
            files = sorted(c.rglob("*.parquet"))
            if not files:
                continue
            schema = pq.ParquetFile(files[0]).schema_arrow
            return pd.DataFrame([{"字段": n, "类型": str(t)} for n, t in
                                 zip(schema.names, schema.types)])
    return pd.DataFrame()


def sql_file_text(query_id: str) -> str:
    """按查询编号读取对应 SQL 文件原文。"""
    for layer in ("dwd", "dws", "ads"):
        for f in (Path(__file__).resolve().parents[1] / "sql" / layer).glob(f"{query_id}_*.sql"):
            return f.read_text(encoding="utf-8")
    return ""


def data_dictionary_md() -> str:
    path = Path(__file__).resolve().parents[1] / "docs" / "data_dictionary.md"
    return path.read_text(encoding="utf-8") if path.exists() else ""
