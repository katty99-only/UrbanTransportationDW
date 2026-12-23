"""SparkSession 统一管理。

- 读取 config.settings 中的 Spark 参数；
- 限制 local 模式并发，避免笔记本内存溢出；
- 提供 get_spark() 单例、stop_spark() 停机函数。
"""
from __future__ import annotations

import os
from pathlib import Path

from pyspark.sql import SparkSession

from config.settings import SPARK_APP_NAME, SPARK_CONFIG
from config.logging_config import setup_logging

log = setup_logging("spark")

_spark: SparkSession | None = None


def _configure_windows_native() -> None:
    """Windows 环境适配：Hadoop 原生库（winutils/hadoop.dll）必须在 PATH 与 java.library.path 中。"""
    if os.name != "nt":
        return
    hadoop_home = os.getenv("HADOOP_HOME", r"C:\hadoop")
    hadoop_bin = os.path.join(hadoop_home, "bin")
    if os.path.isdir(hadoop_bin):
        os.environ["HADOOP_HOME"] = hadoop_home
        path = os.environ.get("PATH", "")
        if hadoop_bin.lower() not in path.lower():
            os.environ["PATH"] = hadoop_bin + os.pathsep + path
        # JVM 启动参数（JAVA_TOOL_OPTIONS 对所有 java 进程生效，最可靠）
        tool_opts = os.environ.get("JAVA_TOOL_OPTIONS", "")
        lib_opt = f"-Djava.library.path={Path(hadoop_bin).as_posix()}"
        if "java.library.path" not in tool_opts:
            os.environ["JAVA_TOOL_OPTIONS"] = (tool_opts + " " + lib_opt).strip()


def get_spark(app_name_suffix: str = "") -> SparkSession:
    global _spark
    if _spark is not None and not _spark._sc._jsc.sc().isStopped():  # type: ignore[attr-defined]
        return _spark
    _configure_windows_native()
    os.environ.setdefault("PYSPARK_PYTHON", os.sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", os.sys.executable)
    builder = SparkSession.builder.appName(f"{SPARK_APP_NAME}{app_name_suffix}")
    for k, v in SPARK_CONFIG.items():
        builder = builder.config(k, v)
    _spark = builder.getOrCreate()
    _spark.sparkContext.setLogLevel("WARN")
    log.info("SparkSession 已启动: version=%s master=%s", _spark.version,
             _spark.sparkContext.master)
    return _spark


def stop_spark() -> None:
    global _spark
    if _spark is not None:
        _spark.stop()
        _spark = None
        log.info("SparkSession 已停止")


def runtime_info(spark: SparkSession) -> dict:
    sc = spark.sparkContext
    jvm = sc._jvm
    return {
        "spark_version": spark.version,
        "master": sc.master,
        "default_parallelism": sc.defaultParallelism,
        "java_version": jvm.java.lang.System.getProperty("java.version"),
        "spark_cores": spark.conf.get("spark.master"),
        "driver_memory": spark.conf.get("spark.driver.memory", "未显式设置"),
        "shuffle_partitions": spark.conf.get("spark.sql.shuffle.partitions"),
        "adaptive_enabled": spark.conf.get("spark.sql.adaptive.enabled"),
    }
