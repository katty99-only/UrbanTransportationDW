# 部署与运行说明

## 一、本机部署（当前已验证状态）

| 项 | 值 |
|---|---|
| 项目路径 | `D:\项目制作\UrbanTransportationDW` |
| Python | 3.11.5（`.venv\Scripts\python.exe`） |
| 看板地址 | `http://localhost:8501` |
| 元数据库 | `metadata/utdw.db`（SQLite） |

## 二、从零部署步骤

### 1. 准备 Python 与虚拟环境

```powershell
cd D:\项目制作\UrbanTransportationDW
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -r requirements.txt
```

### 2. 准备 JDK 21

Spark 4.0.5 需要 JDK 17/21。本项目使用 `D:\jdk\jdk-21.0.2`，并将 `JAVA_HOME` 指向该目录。

### 3. Windows 三件套（关键，缺一不可）

1. **缩短 SPARK_HOME**：pyspark 的 jar 目录路径过长会让 Windows 命令行（32767 字符）溢出，报
   `ClassNotFoundException: org.apache.spark.deploy.SparkSubmit`。
   ```powershell
   cmd /c mklink /J C:\spark "D:\项目制作\UrbanTransportationDW\.venv\Lib\site-packages\pyspark"
   ```
2. **winutils + hadoop.dll**：放到 `C:\hadoop\bin`（Hadoop 3.3.6 版本）。
3. **库路径必须用正斜杠**：`.env` 中
   ```
   HADOOP_HOME=C:\hadoop
   JAVA_TOOL_OPTIONS=-Djava.library.path=C:/hadoop/bin
   ```
   反斜杠会被 Java 属性解析吞掉，实际变成 `C:hadoopbin`，导致
   `UnsatisfiedLinkError: NativeIO$Windows.access0`。

### 4. 配置环境变量

复制 `.env.example` 为 `.env`，按需修改：

```
SPARK_HOME=C:\spark
HADOOP_HOME=C:\hadoop
SPARK_MASTER=local[4]
SPARK_DRIVER_MEMORY=2g
SPARK_SHUFFLE_PARTITIONS=8
TLC_MONTHS=2024-01,2024-02,2024-03
DATABASE_URL=sqlite:///D:/项目制作/UrbanTransportationDW/metadata/utdw.db
```

### 5. 执行管道

```powershell
$env:PYTHONUTF8="1"; $env:PYTHONPATH=(Get-Location).Path
python scripts\run_pipeline.py            # 下载→校验→ODS→DWD→DWS→ADS→SQL→质量
```

已有原始数据时跳过下载：`python scripts\run_pipeline.py --skip-download`。

### 6. 启动看板

```powershell
python scripts\start_app.py       # 或 streamlit run "dashboard/首页总览.py" --server.port 8501
```

浏览器打开 `http://localhost:8501`。

### 7. 运行测试

```powershell
python -m pytest -q                          # 全部
python -m pytest -q -m "not spark"           # 只跑不依赖 Spark 的用例
```

## 三、切换到 PostgreSQL

```powershell
# .env
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/utdw
```
安装驱动 `pip install psycopg[binary]`，然后重跑 `python -m spark.jobs.build_ads` 即可把 ADS 指标写入 PG。
表结构由 SQLAlchemy 声明，无需修改代码。

## 四、资源占用参考（本机实测）

| 阶段 | 主要消耗 | 参考耗时 |
|---|---|---|
| 下载 3 个月数据（160 MB） | 网络 | 视带宽，约 1–3 min |
| ODS | 磁盘写 | 约 30 s |
| DWD | CPU + 磁盘 | 约 60–90 s |
| DWS | CPU | 约 30 s |
| ADS | CPU | 约 25 s |
| 25 条 SQL | CPU | 约 36 s |
| 质量检查 | CPU | 约 30 s |
| 性能基准 | CPU + 内存 | 约 90 s |

磁盘占用：raw 160 MB + ODS 约 500 MB + DWD 约 800 MB + 隔离区约 30 MB + DWS/ADS 数十 MB，合计约 1.6 GB。

## 五、常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `No module named 'spark'` | 未设 PYTHONPATH | `$env:PYTHONPATH=(Get-Location).Path` 或用 `python -m` 方式运行 |
| `OutOfMemoryError: Java heap space` | driver 堆不足 / 在 driver 缓存大表 | 调 `SPARK_DRIVER_MEMORY`；避免对大表 `cache()` |
| `NativeIO$Windows.access0` | 库路径反斜杠 | 改 `.env` 为 `C:/hadoop/bin` |
| 看板空白 | ADS 未构建 | 先跑 `python -m spark.jobs.build_ads` |
| 看板时间显示偏移 | PySpark 取 timestamp 用 JVM 默认时区 | 已在代码里改为 SQL 侧格式化为字符串 |

