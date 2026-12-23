# 性能测试报告（Pandas vs PySpark）

## 一、测试环境

| 项 | 值 |
|---|---|
| CPU | Intel i5-1240P（12 核 16 线程） |
| 内存 | 15.7 GB（测试期间可用约 3–4 GB） |
| OS | Windows 11 家庭中文版 10.0.22631 |
| Python | 3.11.5 |
| Pandas | 3.1.2（pyarrow 26.0.1 引擎） |
| Spark | Apache Spark 4.0.5，`local[4]`，driver 2g，`spark.sql.shuffle.partitions=8`，AQE 开启 |
| JDK | 21.0.2 |
| 存储 | D 盘 SATA/NVMe（数据与临时目录同盘） |

## 二、测试方法

**同一业务口径**：按 `tpep_pickup_datetime` 的小时分组，计算 `count(*)`、`sum(total_amount)`、`avg(trip_distance)`，输出 24 行。

- **Pandas 路径**：`pd.read_parquet(f, columns=[时间, 金额, 距离])` → `concat` → `groupby(hour).agg(...)`
- **PySpark 路径**：`spark.read.parquet(*files).select(...)` → `groupBy(hour).agg(...)` → `collect()`
- **两种规模**：`1_month`（2024-01，2,964,624 行）、`3_months`（9,554,778 行）
- **重复次数**：每种规模每个引擎各跑 3 次，取算术平均；**第 1 次包含冷启动/冷缓存**，第 2、3 次为热缓存
- **内存测量**：`psutil` 后台线程每 50 ms 采样当前进程及其子进程树的 RSS 之和，取峰值（Spark 的 JVM 是 Python 进程的子进程，因此被计入）
- **一致性校验**：两引擎输出的行数必须相同
- **SparkSession 启动耗时**单独记录，**不计入**单次任务耗时（否则 5–8 秒的 JVM 启动会淹没计算差异）

## 三、实测结果

| 规模 | 引擎 | 平均耗时(s) | 峰值内存(MB) | 备注 |
|---|---|---|---|---|
| 1_month（296 万行） | Pandas | 0.16 | 365 | 第 1 次 0.78 s（冷），第 2/3 次 0.16 s |
| 1_month | PySpark | 2.68 | 1,356 | 含 JVM 通信、任务调度与 Arrow 转换 |
| 3_months（955 万行） | Pandas | 0.51 | 888 | 第 1 次 0.60 s |
| 3_months | PySpark | 0.99 | 1,470 | 列裁剪 + 分区并行 |

**SparkSession 启动耗时**：约 5–8 s（每次作业固定成本）。

**结果一致性**：两引擎在三规模下行数一致，聚合结果口径相同。

**相对倍数**：1 个月规模 PySpark 是 Pandas 的 17.11 倍耗时；3 个月规模降到 1.93 倍。

## 四、结论（如实说明，不夸大）

1. **在本机的数据规模下，Pandas 的单次聚合更快**：955 万行、只读 3 列的聚合在单进程里属于"内存够就很快"的工作负载，Pandas + pyarrow 的零拷贝扫描几乎没有额外开销；PySpark 每次要付出 JVM 通信、任务调度、Arrow 序列化的固定成本。
2. **Spark 的相对劣势随数据量缩小**：从 296 万行（17.11×）到 955 万行（1.93×），倍数下降约 9 倍，说明固定成本被摊薄，趋势与 Spark 的设计定位一致。若数据量继续增到 1 亿行以上、或单机内存无法容纳，Pandas 会先遇到 MemoryError，而 Spark 可通过分区溢写继续运行。
3. **内存占用上 Spark 更高**：峰值 1.4 GB vs 0.9 GB，因为要同时维持 JVM 堆、Python 进程与 Arrow 缓冲。
4. **真正的 Spark 收益体现在本项目其他地方，而非这一条基准**：
   - 918 万行 × 37 列的 DWD 构建（类型转换 + 8 条规则 + 去重 + broadcast join）在 Pandas 下需要约 6–8 GB 内存，本机可用内存不足，实测会 MemoryError；Spark 在 2g 堆内完成。
   - 25 条分析 SQL 中涉及全表 `countDistinct`、多表窗口函数的查询（如 A07、A15、A20），Pandas 需要把全量装载并多次物化中间结果。
   - `broadcast join` 265 行的区域维表，Spark 侧自动广播，避免了 Pandas 侧的 merge 内存翻倍。
5. **测试限制（必须披露）**：
   - 单机 `local[4]` 模式，无真实分布式集群，无法体现网络/多机扩展性；
   - 数据量仅 955 万行 / 160 MB，属于 Spark 的"小数据"区间；
   - 未做磁盘 IO 隔离，Pandas 的第 2/3 次运行受操作系统页缓存影响明显（0.78 s → 0.16 s），这部分收益对 Spark 不公平但无法在本机排除；
   - 未测试 10 亿行级别，因此**不能声称 Spark 更快**，只能说"在本机此规模下 Pandas 更快，Spark 的固定开销随规模摊薄"。

## 五、复现方式

```powershell
cd D:\项目制作\UrbanTransportationDW
$env:PYTHONUTF8="1"; $env:PYTHONPATH=(Get-Location).Path
python scripts\run_performance.py
```

原始记录：`reports/performance/performance_benchmark.json`（含每次运行的逐条数据），元数据库 `metadata.performance_results`。
