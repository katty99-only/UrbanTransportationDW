# 项目进度

> 最近更新：2026-12-23 23:35（Asia/Shanghai）
> 当前阶段：阶段 6 — SQL 分析中心（执行中）

## 一、总体阶段状态

| 阶段 | 名称 | 状态 |
|---|---|---|
| 1 | 环境检查与项目初始化 | ✅ 完成 |
| 2 | 数据集获取与验证 | ✅ 完成 |
| 3 | 数据接入与 ETL 清洗 | ✅ 完成 |
| 4 | 四层数据仓库（ODS/DWD/DWS/ADS） | ✅ 完成 |
| 5 | Spark 分布式计算 | ✅ 完成 |
| 6 | SQL 分析中心（25 条） | 🔄 执行中 |
| 7 | Streamlit 可视化平台 | 🔄 页面代码完成，待真实数据联调 |
| 8 | 数据质量体系 | ⏳ 待执行 |
| 9 | 性能基准（Pandas vs PySpark） | ⏳ 待执行 |
| 10 | 自动化测试（pytest） | ⏳ 待执行 |
| 11 | 文档、截图与最终交付 | ⏳ 进行中（architecture/database_design/etl_design 已完成） |

## 二、已完成任务

- [x] 环境检查：Windows 11 / Python 3.11.5 / JDK 21.0.2 / Spark 4.0.5 / Git 2.56.0，见 `docs/environment_check.md`
- [x] 解决 3 个 Windows Spark 阻塞问题（SparkSubmit 类路径、winutils、`java.library.path` 反斜杠），固化到 `spark/session.py` 与 `.env`
- [x] 虚拟环境与依赖安装（`requirements.txt` 全版本固定）
- [x] 下载 NYC TLC Yellow Taxi 2024-01/02/03 + zone lookup，SHA256 清单落盘
- [x] ODS 构建：9,554,778 行，按 `data_month` 分区
- [x] DWD 构建：9,184,665 行（异常 370,112 / 3.873%），37 字段，异常隔离留档
- [x] DWS 构建：7 张主题表，454 行
- [x] ADS 构建：12 张应用表，全部写入 SQLite 服务库
- [x] 25 条 SQL 文件编写完成（`sql/dwd` 18 条 + `sql/dws` 7 条）
- [x] 元数据库 `metadata/utdw.db`：dataset_registry / ingest_batches / task_log / quality_results / sql_results / performance_results
- [x] 看板代码：`dashboard/首页总览.py` + 8 个页面 + 公共组件 + 数据访问层

## 三、正在执行

- 25 条 SQL 的真实执行与结果落盘（`reports/sql_results/`、`reports/sql_catalog.md`）

## 四、待完成

- [ ] 数据质量报告（`reports/quality/`）
- [ ] 性能基准报告（`reports/performance/`）
- [ ] pytest 全量测试与修复
- [ ] 看板启动与核心页面截图（`reports/screenshots/`）
- [ ] 数据字典生成（`docs/data_dictionary.md`）
- [ ] README / test_report / performance_report / deployment / demo_video_script / resume_bullet
- [ ] Git 初始化与首次提交

## 五、测试通过情况

| 类型 | 结果 |
|---|---|
| 分层数量守恒（ODS = DWD + 隔离 + 去重） | ✅ 差额 0 |
| DWD 严格落在 data_month | ✅ 通过 |
| DWS 月度 = 3、日度 = 91 | ✅ 通过 |
| ADS 12 表行数与预期一致 | ✅ 通过 |
| pytest | 待执行 |

## 六、已解决问题

1. Spark 提交类路径超长 → 用 junction 缩短 `SPARK_HOME` 路径
2. `NativeIO$Windows.access0` → 库路径正斜杠
3. DWS 首次 OOM → 移除全量 cache，改为逐表扫描
4. 月度/日度汇总月份与天数超标 → R3 严格同月
5. 清洗过度（10.4% 异常率）→ 空值保留、仅剔除越界

## 七、未解决问题

- 同比分析（A18）在仅 3 个月数据下必然空结果，已在 SQL 注释说明，属数据覆盖限制
- 本机无 PostgreSQL，改用 SQLite（`DATABASE_URL` 可一键切换），已在文档披露

## 八、下一步自动执行

1. 校验 25 条 SQL 全部执行成功，生成 SQL 目录
2. 运行数据质量检查，生成质量报告
3. 运行性能基准，生成对比报告
4. 运行 pytest 并修复失败项
5. 启动 Streamlit，截图核心页面
6. 补齐文档与 Git 提交

