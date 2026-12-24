# 项目进度

> 最近更新：2026-12-23 23:58（Asia/Shanghai）
> 当前阶段：阶段 10 — 最终交付（文档、截图、Git 已完成）

## 一、总体阶段状态

| 阶段 | 名称 | 状态 |
|---|---|---|
| 1 | 环境检查与项目初始化 | ✅ 完成 |
| 2 | 数据集获取与验证 | ✅ 完成 |
| 3 | 数据接入与 ETL 清洗 | ✅ 完成 |
| 4 | 四层数据仓库（ODS/DWD/DWS/ADS） | ✅ 完成 |
| 5 | Spark 分布式计算 | ✅ 完成 |
| 6 | SQL 分析中心（25 条） | ✅ 完成 |
| 7 | Streamlit 可视化平台（11 视图） | ✅ 完成 |
| 8 | 数据质量体系（22 项） | ✅ 完成 |
| 9 | 性能基准（Pandas vs PySpark） | ✅ 完成 |
| 10 | 自动化测试（66 用例） | ✅ 完成 |
| 11 | 文档、截图、Git 与交付 | ✅ 完成 |

## 二、已完成任务

- [x] 环境检查：Windows 11 / Python 3.11.5 / JDK 21.0.2 / Spark 4.0.5 / Git 2.56.0（`docs/environment_check.md`）
- [x] 解决 3 个 Windows Spark 阻塞问题（jar 路径超长、winutils、`java.library.path` 反斜杠）
- [x] 下载 NYC TLC 2024-01/02/03 + zone lookup，SHA256 清单
- [x] ODS 9,554,778 行（按 data_month 分区，目录结构已修正为单层）
- [x] DWD 9,184,665 行 / 37 字段，隔离区 370,112 行（异常率 3.873%）
- [x] DWS 7 张表 454 行；ADS 12 张表全部写入 SQLite
- [x] 25 条分析 SQL 真实执行 25/25，耗时 43.1 s，结果 CSV + 目录落盘
- [x] 数据质量 22 项检查全部通过（含时间范围口径修正）
- [x] 性能基准：2 规模 × 3 次，两引擎结果一致
- [x] pytest 66 用例全绿（修复 7 个测试侧问题、6 个看板侧问题）
- [x] 看板 11 视图联调通过，8 张核心截图入库
- [x] 数据字典 236 字段生成
- [x] 文档 11 份（架构/库设计/字典/ETL/测试/性能/部署/演示脚本/简历/环境/进度+日志）
- [x] Git 初始化并首次提交（119 个文件，commit f2cd969）

## 三、正在执行

- 整体复核：确认看板在最终代码下仍正常、README 数据与本轮一致

## 四、待完成（可选增强）

- [ ] 如需扩展到更多月份，仅改 `TLC_MONTHS` 后重跑 `scripts/run_pipeline.py`
- [ ] 如需 PostgreSQL，改 `DATABASE_URL` 后重跑 `build_ads`
- [ ] 演示视频按 `docs/demo_video_script.md` 录制（脚本已完成，未拍摄）

## 五、测试通过情况

| 类型 | 结果 |
|---|---|
| 分层数量守恒（ODS = DWD + 隔离 + 去重） | ✅ 差额 0 |
| DWD 严格落在 data_month | ✅ 违规 0 |
| DWS 月度 = 3、日度 = 91 | ✅ |
| ADS 12 表非空 | ✅ |
| 25 条 SQL | ✅ 25/25 |
| 质量检查 | ✅ 22/22 |
| pytest | ✅ 66/66 |

## 六、已解决问题（累计）

1. Spark 提交类路径超长 → junction 缩短 `SPARK_HOME`
2. `NativeIO$Windows.access0` → 库路径正斜杠
3. DWS 首次 OOM → 移除全量 cache
4. 月度/日度汇总月份与天数超标 → R3 严格同月
5. 清洗过度（10.4% 异常率）→ 空值保留、仅剔除越界
6. ODS 目录同名嵌套 → 修正写入路径并重建
7. PySpark timestamp 转 datetime 时区偏移 → SQL 侧格式化
8. 测试样本全被剔除 / 时区重解释 → 改为 Spark 直接读 Parquet 取样
9. 看板：侧边栏名、KPI 换行、质量页字段名、性能页内存单位、SQL 清单重复、导入批次重复累计

## 七、未解决问题

- 同比 A18 在 3 个月数据下为空（数据覆盖限制，已注明）
- 本机无 PostgreSQL，服务层用 SQLite（可一键切换，已披露）

## 八、下一步

按用户后续指令扩展月份或调整展示；当前版本已满足 14 项验收标准。

## 九、UI/UX 视觉升级（第 13 轮，已完成）

- 设计系统落地：`.streamlit/config.toml` + `dashboard/components.py` 组件库，9 个页面统一页头、指标卡、白卡面板、表格、图表主题。
- 逐页改造：首页 / 数据管理 / ETL / 数据仓库 / SQL 中心 / 时空 / 质量 / 性能 / 项目说明，全部图表使用真实 ADS 与元数据结果。
- 修复缺陷 13 项（侧栏塌陷、条外数值裁切、月度轴类型、双轴挤占、Sankey 标签重叠、空列与横向溢出等），详见 `docs/ui_upgrade.md`。
- 证据：`reports/screenshots_v2/`（1600×1000、`tall/` 1600×2400、`narrow1280/` 1280×900）、`reports/ui_compare/`（逐页前后对比 + 九页总览）、`reports/ui_layout_check.json`。
- 回归：`pytest -q` 66 passed。
