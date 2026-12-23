"""任务记录与元数据服务（SQLAlchemy + SQLite/PostgreSQL 可切换）。

职责：
1. 元数据库表结构初始化（数据集注册、导入批次、任务日志、质量结果、SQL 结果、性能结果）。
2. 任务执行记录：开始/结束/输入输出量/状态/错误信息。
3. 对外提供 engine，供 ADS 服务层与 Streamlit 看板查询。
"""
from __future__ import annotations

import json
import time
import uuid
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Iterator

import pandas as pd
from sqlalchemy import (
    DateTime, Float, Integer, String, Text, create_engine, text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

from config.settings import DATABASE_URL


class Base(DeclarativeBase):
    pass


class DatasetRegistry(Base):
    __tablename__ = "dataset_registry"
    dataset_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str] = mapped_column(Text)
    license_note: Mapped[str] = mapped_column(Text, default="")
    description: Mapped[str] = mapped_column(Text, default="")
    registered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class IngestBatch(Base):
    __tablename__ = "ingest_batches"
    batch_id: Mapped[str] = mapped_column(String(48), primary_key=True)
    dataset_id: Mapped[str] = mapped_column(String(64), index=True)
    file_name: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str] = mapped_column(Text)
    data_month: Mapped[str] = mapped_column(String(16))
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    ods_path: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="pending")
    ingested_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class TaskLog(Base):
    __tablename__ = "task_log"
    task_id: Mapped[str] = mapped_column(String(48), primary_key=True)
    task_name: Mapped[str] = mapped_column(String(120), index=True)
    task_type: Mapped[str] = mapped_column(String(40))
    layer: Mapped[str] = mapped_column(String(16), default="")
    start_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    end_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    duration_sec: Mapped[float] = mapped_column(Float, default=0.0)
    input_rows: Mapped[int] = mapped_column(Integer, default=0)
    output_rows: Mapped[int] = mapped_column(Integer, default=0)
    rejected_rows: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(24), default="running")
    error_message: Mapped[str] = mapped_column(Text, default="")
    params_json: Mapped[str] = mapped_column(Text, default="{}")


class QualityResult(Base):
    __tablename__ = "quality_results"
    check_id: Mapped[str] = mapped_column(String(48), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(48), index=True)
    check_name: Mapped[str] = mapped_column(String(120))
    layer: Mapped[str] = mapped_column(String(16), default="")
    table_name: Mapped[str] = mapped_column(String(120), default="")
    metric_value: Mapped[float] = mapped_column(Float, default=0.0)
    threshold: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(16), default="pass")
    detail: Mapped[str] = mapped_column(Text, default="")
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class SqlResult(Base):
    __tablename__ = "sql_results"
    result_id: Mapped[str] = mapped_column(String(48), primary_key=True)
    query_id: Mapped[str] = mapped_column(String(16), index=True)
    query_name: Mapped[str] = mapped_column(String(160))
    layer: Mapped[str] = mapped_column(String(16), default="")
    executed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    duration_sec: Mapped[float] = mapped_column(Float, default=0.0)
    output_path: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(16), default="success")
    error_message: Mapped[str] = mapped_column(Text, default="")


class PerformanceResult(Base):
    __tablename__ = "performance_results"
    run_id: Mapped[str] = mapped_column(String(48), primary_key=True)
    engine: Mapped[str] = mapped_column(String(24))
    scenario: Mapped[str] = mapped_column(String(120))
    scale_rows: Mapped[int] = mapped_column(Integer, default=0)
    duration_sec: Mapped[float] = mapped_column(Float, default=0.0)
    peak_memory_mb: Mapped[float] = mapped_column(Float, default=0.0)
    repeat_idx: Mapped[int] = mapped_column(Integer, default=1)
    notes: Mapped[str] = mapped_column(Text, default="")
    measured_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


_engine = create_engine(DATABASE_URL, future=True)


def get_engine():
    return _engine


def init_metadata_db() -> None:
    Base.metadata.create_all(_engine)


@contextmanager
def session_scope() -> Iterator[Session]:
    session = Session(_engine, future=True)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _new_id(prefix: str) -> str:
    return f"{prefix}_{datetime.now():%Y%m%d%H%M%S}_{uuid.uuid4().hex[:6]}"


def register_dataset(dataset_id: str, name: str, source_url: str, description: str = "",
                     license_note: str = "") -> None:
    init_metadata_db()
    with session_scope() as s:
        obj = s.get(DatasetRegistry, dataset_id)
        if obj is None:
            s.add(DatasetRegistry(dataset_id=dataset_id, name=name, source_url=source_url,
                                  description=description, license_note=license_note,
                                  registered_at=datetime.now()))


def record_batch(dataset_id: str, file_name: str, source_url: str, data_month: str,
                 row_count: int, size_bytes: int, ods_path: str, status: str = "success") -> str:
    init_metadata_db()
    batch_id = _new_id("batch")
    with session_scope() as s:
        s.add(IngestBatch(batch_id=batch_id, dataset_id=dataset_id, file_name=file_name,
                          source_url=source_url, data_month=data_month, row_count=row_count,
                          size_bytes=size_bytes, ods_path=ods_path, status=status,
                          ingested_at=datetime.now()))
    return batch_id


class TaskRecorder:
    """上下文管理器：自动写入开始时间、结束时间、状态与异常信息。"""

    def __init__(self, task_name: str, task_type: str, layer: str = "", params: dict | None = None):
        init_metadata_db()
        self.task_id = _new_id(task_type)
        self.task_name = task_name
        self.task_type = task_type
        self.layer = layer
        self.params = params or {}
        self.start = datetime.now()
        self._t0 = time.perf_counter()
        self.input_rows = 0
        self.output_rows = 0
        self.rejected_rows = 0
        self._written = False

    def __enter__(self) -> "TaskRecorder":
        with session_scope() as s:
            s.add(TaskLog(task_id=self.task_id, task_name=self.task_name, task_type=self.task_type,
                          layer=self.layer, start_time=self.start, status="running",
                          params_json=json.dumps(self.params, ensure_ascii=False, default=str)))
        self._written = True
        return self

    def set_counts(self, input_rows: int | None = None, output_rows: int | None = None,
                   rejected_rows: int | None = None) -> None:
        if input_rows is not None:
            self.input_rows = int(input_rows)
        if output_rows is not None:
            self.output_rows = int(output_rows)
        if rejected_rows is not None:
            self.rejected_rows = int(rejected_rows)

    def __exit__(self, exc_type, exc, tb) -> bool:
        duration = time.perf_counter() - self._t0
        with session_scope() as s:
            task = s.get(TaskLog, self.task_id)
            if task is not None:
                task.end_time = datetime.now()
                task.duration_sec = round(duration, 2)
                task.input_rows = self.input_rows
                task.output_rows = self.output_rows
                task.rejected_rows = self.rejected_rows
                task.status = "failed" if exc_type else "success"
                task.error_message = f"{exc_type.__name__}: {exc}" if exc_type else ""
        return False


def record_quality(run_id: str, check_name: str, layer: str, table_name: str,
                   metric_value: float, threshold: str, status: str, detail: str = "") -> None:
    with session_scope() as s:
        s.add(QualityResult(check_id=_new_id("qc"), run_id=run_id, check_name=check_name,
                            layer=layer, table_name=table_name, metric_value=float(metric_value),
                            threshold=threshold, status=status, detail=detail,
                            checked_at=datetime.now()))


def record_sql(query_id: str, query_name: str, layer: str, row_count: int, duration_sec: float,
               output_path: str, status: str = "success", error_message: str = "") -> None:
    with session_scope() as s:
        s.add(SqlResult(result_id=_new_id("sql"), query_id=query_id, query_name=query_name,
                        layer=layer, row_count=row_count, duration_sec=round(duration_sec, 3),
                        output_path=output_path, status=status, error_message=error_message,
                        executed_at=datetime.now()))


def record_performance(engine_name: str, scenario: str, scale_rows: int, duration_sec: float,
                       peak_memory_mb: float, repeat_idx: int, notes: str = "") -> str:
    run_id = _new_id("perf")
    with session_scope() as s:
        s.add(PerformanceResult(run_id=run_id, engine=engine_name, scenario=scenario,
                                scale_rows=int(scale_rows), duration_sec=round(duration_sec, 3),
                                peak_memory_mb=round(peak_memory_mb, 1), repeat_idx=repeat_idx,
                                notes=notes, measured_at=datetime.now()))
    return run_id


def write_serving_table(df: pd.DataFrame, table: str) -> int:
    """把 ADS 结果写入服务层数据库，供看板/分析模块查询。"""
    with _engine.begin() as conn:
        conn.execute(text(f'DROP TABLE IF EXISTS "{table}"'))
    df.to_sql(table, _engine, index=False, if_exists="replace")
    return len(df)


def read_table(table: str, limit: int | None = None) -> pd.DataFrame:
    sql = f'SELECT * FROM "{table}"'
    if limit:
        sql += f" LIMIT {limit}"
    try:
        with _engine.connect() as conn:
            return pd.read_sql(text(sql), conn)
    except Exception:
        return pd.DataFrame()


def list_serving_tables(prefix: str = "ads_") -> list[str]:
    with _engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )).fetchall()
    return [r[0] for r in rows if r[0].startswith(prefix)]


def table_row_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    for t in list_serving_tables(""):
        try:
            counts[t] = len(read_table(t))
        except Exception:
            counts[t] = 0
    return counts


def fetch_df(sql: str, params: dict[str, Any] | None = None) -> pd.DataFrame:
    with _engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})
