# 环境检查报告（阶段一）

检查时间：2026-12-23
检查方式：PowerShell 实际命令探测 + Python 导入验证 + Spark 真实任务冒烟测试

## 一、硬件与操作系统

| 项目 | 实测值 |
|---|---|
| 操作系统 | Windows 11 家庭中文版 10.0.22631（64 位） |
| CPU | 12th Gen Intel Core i5-1240P，12 核 16 线程 |
| 内存 | 15.7 GB（开发时可用空闲约 3.2 GB，因此 Spark 采用 local[4] + 2g driver） |
| 磁盘 | C: 120 GB（空闲 13.7 GB）；D: 337.2 GB（空闲 118.2 GB，项目与数据全部落在 D 盘） |
| 显卡 | 集成显卡，无 GPU 计算需求 |

## 二、软件环境

| 组件 | 版本 / 状态 | 说明 |
|---|---|---|
| Python（项目虚拟环境） | 3.11.5 | `.venv` 独立虚拟环境，不污染系统 Python 3.13 |
| JDK | 21.0.2 LTS（D:\jdk\jdk-21.0.2） | Spark 4.x 支持的 Java 17/21 |
| PySpark | 4.0.5 | pip 安装，含 278 个 Spark jar |
| Hadoop 原生库 | winutils.exe + hadoop.dll（3.3.6，C:\hadoop\bin） | Windows 下 Parquet 写入必需 |
| 数据库 | SQLite（SQLAlchemy 2.1.10） | 本机未安装 PostgreSQL 服务且无管理员安装权限，按"其他选定数据库"方案落地 |
| Git | 2.56.0.windows.4 | 项目版本管理 |
| pytest | 9.2.0 | 自动化测试 |
| Streamlit / Plotly | 1.69.0 / 7.2.0 | 交互式看板 |
| pandas / numpy / pyarrow | 3.1.2 / 2.4.6 / 26.0.1 | 小规模对照分析与指标服务 |

## 三、发现的问题与解决方式

1. **PySpark 启动报 `ClassNotFoundException: org.apache.spark.deploy.SparkSubmit`**
   - 原因：Windows 命令行长度上限（32767 字符），venv 内 `pyspark` 目录路径过长，278 个 jar 拼接的 `-cp` 被截断。
   - 解决：创建目录联接 `C:\spark` → `.venv\Lib\site-packages\pyspark`，在 `.env` 中设置 `SPARK_HOME=C:\spark`，类路径长度降至约 11k 字符。

2. **`HADOOP_HOME and hadoop.home.dir are unset`**
   - 原因：Windows 上 Hadoop `Shell` 静态初始化需要 winutils。
   - 解决：下载 Hadoop 3.3.6 winutils（`winutils.exe`、`hadoop.dll`）到 `C:\hadoop\bin`，设置 `HADOOP_HOME=C:\hadoop`。

3. **`UnsatisfiedLinkError: NativeIO$Windows.access0`**
   - 原因：`-Djava.library.path=C:\hadoop\bin` 中的反斜杠被 Java 属性语法当作转义符，实际值为 `C:hadoopbin`，原生库无法加载。
   - 解决：库路径统一改用正斜杠（`C:/hadoop/bin`），并同时写入 `JAVA_TOOL_OPTIONS` 与 `spark.driver.extraLibraryPath`。
   - 验证：`df.write.parquet` 成功写入并回读，`spark.sql` 查询返回正确结果（见 `logs/spark.log`）。

4. **PostgreSQL 不可用**
   - 原因：系统未安装 PostgreSQL，`psql` 不存在，无服务实例，安装服务需要管理员权限且会长期占用内存。
   - 解决：数据服务层改用 SQLite，通过 SQLAlchemy 统一访问，`DATABASE_URL` 可一键切换为 PostgreSQL，代码层无差异；该决策记录在 `DEVELOPMENT_LOG.md`。

5. **内存余量偏低（约 3.2 GB）**
   - 处理：Spark 使用 `local[4]`、`spark.driver.memory=2g`、`spark.sql.shuffle.partitions=8`、开启 AQE；数据按月处理，避免一次性全量 cache。

## 四、环境验证结果

| 验证项 | 结果 |
|---|---|
| `python -c "import pyspark, pandas, streamlit, plotly, sqlalchemy, pyarrow"` | 通过 |
| SparkSession 启动（spark 4.0.5 / Java 21.0.2 / local[4]） | 通过 |
| DataFrame 写入 Parquet 并回读 | 通过（3 行，求和正确） |
| Spark SQL 查询 | 通过 |
| 网络可达性（pypi.org / nyc.gov / TLC 数据直链） | 通过（HTTP 200） |
| 数据下载 | 通过，3 个月文件合计约 145 MB |

## 五、结论

环境满足项目全部要求，具备真实执行 PySpark 分布式计算、Parquet 分层存储、SQL 分析与 Streamlit 可视化看板的完整条件。Windows 特有的三个适配点已固化为配置（`.env` + `spark/session.py`），在 Linux/macOS 上无需 `C:\spark`、`C:\hadoop` 两项即可运行。
