"""项目全局配置：路径、数据源、Spark 参数、数据库连接。

所有路径均基于项目根目录解析，避免依赖当前工作目录。
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# ---------------------------------------------------------------- 存储路径
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
ODS_DIR = DATA_DIR / "ods"
DWD_DIR = DATA_DIR / "dwd"
DWS_DIR = DATA_DIR / "dws"
ADS_DIR = DATA_DIR / "ads"
QUARANTINE_DIR = DATA_DIR / "quarantine"

LOG_DIR = PROJECT_ROOT / "logs"
REPORT_DIR = PROJECT_ROOT / "reports"
SQL_RESULT_DIR = REPORT_DIR / "sql_results"
QUALITY_REPORT_DIR = REPORT_DIR / "quality"
PERFORMANCE_REPORT_DIR = REPORT_DIR / "performance"
SCREENSHOT_DIR = REPORT_DIR / "screenshots"
SQL_DIR = PROJECT_ROOT / "sql"
METADATA_DIR = PROJECT_ROOT / "metadata"

for _p in (
    RAW_DIR, ODS_DIR, DWD_DIR, DWS_DIR, ADS_DIR, QUARANTINE_DIR,
    LOG_DIR, SQL_RESULT_DIR, QUALITY_REPORT_DIR, PERFORMANCE_REPORT_DIR, METADATA_DIR,
):
    _p.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- 数据库
# 设计说明：规格要求 PostgreSQL，但本机未安装 PostgreSQL 服务且无管理员权限安装。
# 因此数据服务层改用 SQLite（SQLAlchemy 统一访问），仓库分析层仍为 Parquet。
# 切换 PostgreSQL 只需修改环境变量 DATABASE_URL，代码层不变。
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(METADATA_DIR / 'utdw.db').as_posix()}",
)

# ---------------------------------------------------------------- 数据源
TLC_TRIP_DATA_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"
TLC_PAGE_URL = "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page"
TLC_ZONE_LOOKUP_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"
TLC_DATA_DICTIONARY_URL = (
    "https://d37ci6vzurychx.cloudfront.net/misc/taxi_trip_data_dictionary.pdf"
)

DATASET_ID = "nyc_tlc_yellow_taxi"
DATASET_NAME = "NYC TLC Yellow Taxi Trip Records"
# 第一阶段取连续 3 个月，兼顾可运行性与分析价值；可通过环境变量扩展
DEFAULT_MONTHS = [
    m.strip()
    for m in os.getenv("TLC_MONTHS", "2024-01,2024-02,2024-03").split(",")
    if m.strip()
]

# ---------------------------------------------------------------- Spark
SPARK_APP_NAME = "UrbanTransportationDW"
SPARK_MASTER = os.getenv("SPARK_MASTER", "local[4]")
SPARK_DRIVER_MEMORY = os.getenv("SPARK_DRIVER_MEMORY", "2g")
SPARK_SHUFFLE_PARTITIONS = int(os.getenv("SPARK_SHUFFLE_PARTITIONS", "8"))
HADOOP_HOME = os.getenv("HADOOP_HOME", r"C:\hadoop")
_HADOOP_BIN = (Path(HADOOP_HOME) / "bin")
_JAVA_OPTS = "-Dlog4j.rootCategory=WARN,console"
if _HADOOP_BIN.is_dir():
    # 注意：Java 属性中反斜杠会被转义，必须使用正斜杠路径
    _JAVA_OPTS += f" -Djava.library.path={_HADOOP_BIN.as_posix()}"
SPARK_CONFIG = {
    "spark.master": SPARK_MASTER,
    "spark.driver.memory": SPARK_DRIVER_MEMORY,
    "spark.sql.shuffle.partitions": str(SPARK_SHUFFLE_PARTITIONS),
    "spark.sql.adaptive.enabled": "true",
    "spark.sql.adaptive.coalescePartitions.enabled": "true",
    "spark.sql.ansi.enabled": "false",
    "spark.sql.session.timeZone": "America/New_York",
    "spark.ui.showConsoleProgress": "false",
    "spark.driver.extraJavaOptions": _JAVA_OPTS,
    "spark.executor.extraJavaOptions": _JAVA_OPTS,
    "spark.driver.extraLibraryPath": _HADOOP_BIN.as_posix(),
    "spark.executor.extraLibraryPath": _HADOOP_BIN.as_posix(),
    "spark.sql.parquet.compression.codec": "snappy",
    "spark.local.dir": str(METADATA_DIR / "spark_tmp"),
}
(METADATA_DIR / "spark_tmp").mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- 业务参数
# 数据质量阈值（单位：英里 / 美元 / 分钟），说明书见 docs/etl_design.md
MIN_TRIP_DISTANCE = 0.1
MAX_TRIP_DISTANCE = 100.0
MIN_TRIP_DURATION_MIN = 0.5
MAX_TRIP_DURATION_MIN = 1440.0
MIN_TOTAL_AMOUNT = 0.0
MAX_TOTAL_AMOUNT = 1000.0
MAX_PASSENGER_COUNT = 6
MAX_LOCATION_ID = 265
AIRPORT_LOCATION_IDS = {132, 138, 161}  # JFK / LaGuardia / Newark

TIME_PERIOD_BOUNDS = [
    ("凌晨", 0, 6),
    ("早高峰", 6, 10),
    ("日间平峰", 10, 16),
    ("晚高峰", 16, 20),
    ("夜间", 20, 24),
]


def study_period(hour_col: str = "trip_hour") -> str:
    """返回 time_period 的 Spark CASE 表达式 SQL 片段（供 SQL 文件与代码复用）。"""
    whens = []
    for label, start, end in TIME_PERIOD_BOUNDS:
        whens.append(f"WHEN {hour_col} >= {start} AND {hour_col} < {end} THEN '{label}'")
    return "CASE " + " ".join(whens) + " ELSE '未知' END"
