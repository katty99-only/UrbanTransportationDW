# 测试报告

## 一、测试概况

| 项 | 值 |
|---|---|
| 框架 | pytest 9.2.0 |
| 用例总数 | 66 |
| 通过 | 66 |
| 失败 | 0 |
| 跳过（经评估） | 0（有数据时全部真实执行） |
| 执行方式 | `python -m pytest -q`（真实 SparkSession，非 mock） |
| 覆盖范围 | 数据接入、ETL 规则、数仓结构、Spark 能力、SQL 执行、看板指标 |

## 二、用例分布

| 文件 | 用例数 | 类型标记 | 覆盖内容 |
|---|---|---|---|
| `test_ingestion.py` | 10 | 默认 | 下载清单、月份覆盖、19 列字段、行数下限、区域维表 CSV 解析、SHA256 格式 |
| `test_etl.py` | 6 | spark | 8 条规则各命中 1 次、正常行保留、类型转换、去重、距离/时长分桶、真实样本存在异常 |
| `test_warehouse.py` | 8 | integration | 三层分区目录存在、DWD 37 字段（含分区列）、DWS/ADS 非空、日汇总与 DWD 总量一致、DWD 严格落在 data_month |
| `test_spark.py` | 6 | spark | Parquet 往返、Spark SQL 聚合、DWD 派生列正确性、broadcast join 区域、分区写入、LAG 窗口 |
| `test_sql.py` | 28 | spark | 查询数量 ≥20、元数据齐全、编号唯一、25 条查询在 2 万行真实样本视图上逐条执行 |
| `test_dashboard.py` | 8 | integration | KPI 可用、日期过滤、月度环比列、24 小时齐全、区域排名 TopN、流向矩阵方阵、距离分布排序、格式化函数 |

## 三、关键断言与实测值

| 断言 | 实测 |
|---|---|
| 8 条规则各命中 1 次，异常合计 8 行 | 通过（构造 9 行、8 行异常、1 行保留） |
| ODS = DWD + 隔离 + 去重 | 9,554,778 = 9,184,665 + 370,112 + 1，差额 0 |
| DWD 严格落在 data_month | 违规行数 0 |
| DWS 日汇总 = DWD 总量 | 9,184,665 = 9,184,665 |
| 25 条 SQL 可执行 | 25/25 success，总耗时 43.1 s（全量数据） |
| 小时维度 24 小时齐全（工作日/周末） | 通过 |
| 里程-金额相关系数 | 0.9386（真实计算） |

## 四、测试过程中发现并修复的问题

| # | 问题 | 根因 | 修复 |
|---|---|---|---|
| 1 | `COLUMN_ALREADY_EXISTS: data_month`（25 条 SQL 用例全 ERROR） | 测试构造隔离区视图时 `.select("data_month", "*")` 造成重复列 | 去掉多余 select，直接写 filtered DataFrame |
| 2 | `dwd_sample_df.count() == 0` | 样本取原始文件前 2 万行，恰好是 2002/2003 错年记录，全部命中 PICKUP_OUT_OF_MONTH；且 pandas→Spark 中转会按 JVM 时区重解释时间 | 改为 Spark 直接读 Parquet 并按月份窗口过滤后取样 |
| 3 | `test_each_rule_triggers_once` 断言 2 != 1 | R4 用例的 dropoff 与 pickup 相等，先命中 R2 | R4 用例改为 10 秒时长（>0 且 <0.5 分钟） |
| 4 | 区域维表断言失败 | 官方 CSV 带引号，`startswith("LocationID")` 不成立 | 用 `csv` 模块解析表头与行 |
| 5 | `test_dwd_strictly_within_month_window` 报 AnalysisException | 误把表达式写成 `spark.sql("date_format(...)")` | 改用 `F.date_format(F.col(...))` |
| 6 | DWD 字段断言缺 `data_month` | 分区列只存在于目录名，不在 Parquet 文件 schema | 断言时排除分区列 |
| 7 | ODS 分区目录检查失败 | `build_ods.py` 写入路径写成 `ODS_PATH / ODS_TABLE`，产生同名嵌套目录 | 修正为 `ODS_PATH`，清理旧目录后重建 |

## 五、看板联调中发现并修复的问题

| # | 现象 | 修复 |
|---|---|---|
| 1 | 首页侧边栏显示 "app" | 入口文件重命名为 `dashboard/首页总览.py`，同步 `start_app.py` 与文档 |
| 2 | KPI「总营收」换行挤成两行 | 新增 `fmt_money()` 紧凑显示 `$252.3M`，明细放 hint |
| 3 | 数据质量页 `KeyError: 'table'` | ORM 字段名是 `table_name`，修正页面取列与错误信息 |
| 4 | 性能页「内存峰值(MB)」显示字节数 | 展示前 `/2**20` 换算 |
| 5 | SQL 中心显示 50 条（重复执行累积） | 数据层改为按 `query_id` 取最近一次执行记录，显示 25 条 |
| 6 | 数据管理页累计行数翻倍（重复导入） | 汇总口径改为「每个原始文件取最近一次批次」，并加说明 |

## 六、未覆盖/已知限制

- 未做多节点集群测试（本机仅 `local[4]`）
- 未测试 PostgreSQL 路径（本机无服务，仅验证 SQLAlchemy 模型与 SQLite 落地）
- 未做并发用户访问压力测试（看板定位为个人演示）
- 同比（YoY）用例可执行但结果为空（数据仅 3 个月），已在 SQL 注释与看板说明中标注

## 七、复现

```powershell
cd D:\项目制作\UrbanTransportationDW
$env:PYTHONUTF8="1"; $env:PYTHONPATH=(Get-Location).Path
python -m pytest -q
```

最近一次执行日志：`logs/pytest4.out`。
