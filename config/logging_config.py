"""统一日志配置：控制台 + 文件（按天滚动）。"""
from __future__ import annotations

import logging
import logging.handlers
import sys
from datetime import datetime

from config.settings import LOG_DIR

_formatter = logging.Formatter(
    "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", "%Y-%m-%d %H:%M:%S"
)


def setup_logging(name: str = "utdw", level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    if getattr(logger, "_configured", False):
        return logger
    logger.setLevel(level)
    logger.propagate = False

    stream = logging.StreamHandler(stream=sys.stdout)
    stream.setFormatter(_formatter)
    logger.addHandler(stream)

    file_handler = logging.handlers.TimedRotatingFileHandler(
        LOG_DIR / f"{name}.log", when="midnight", backupCount=14, encoding="utf-8"
    )
    file_handler.setFormatter(_formatter)
    logger.addHandler(file_handler)

    logger._configured = True  # type: ignore[attr-defined]
    return logger


def task_log_path(prefix: str = "task") -> str:
    return str(LOG_DIR / f"{prefix}_{datetime.now():%Y%m%d_%H%M%S}.log")
