# 看板 UI/UX 视觉升级说明

> 适用项目：基于 Apache Spark 的城市交通大数据仓库与智能分析平台
> 升级范围：Streamlit + Plotly 看板（9 个页面）的视觉与交互规范
> 原则：不重建项目、不改后端逻辑与数据接口、不动数据库结构；只调整前端呈现层

## 一、升级目标与边界

| 项目 | 说明 |
|---|---|
| 保留不动 | `etl/`、`spark/`、`analytics/`、`monitoring/`、`sql/`、`tests/`、`data/`、`metadata/utdw.db`、`scripts/run_*.py` |
| 允许改动 | `dashboard/`（组件库、页面渲染、图表样式）、`.streamlit/config.toml`（主题）、截图/对比脚本、文档 |
| 数据真实性 | 所有图表与指标均来自 ADS 服务表、`task_log`、`quality_results`、`performance_results`、清洗报告，未新增任何演示数据 |
| 交付口径 | 性能对比统一为「耗时取 3 次中位数、内存取 3 次峰值最大值」 |

## 二、设计系统（统一规范）

`dashboard/components.py` 从 129 行扩到约 500 行，集中承载全部视觉规范，页面只调用组件，不再各写样式。

### 2.1 色彩

| 令牌 | 值 | 用途 |
|---|---|---|
| `--utdw-accent` | `#2563EB` | 主色：主按钮、当前导航、主要数据系列 |
| `--utdw-teal` | `#0E9F9F` | 次级系列、DWD 层标识 |
| `--utdw-amber` | `#D97706` | 对照系列、警告提示、DWS 层标识 |
| `--utdw-danger` | `#DC2626` | 异常/失败、隔离区 |
| `--utdw-success` | `#0E9F6E` | 通过/成功 |
| `--utdw-surface` | `#FFFFFF` | 卡片底 |
| `--utdw-bg` | `#F6F8FB` | 页面底 |
| `--utdw-border` | `#E4E9F2` | 1px 描边 |
| `--utdw-text` / `--utdw-text-2` / `--utdw-muted` | `#0F172A` / `#334155` / `#64748B` | 三级文字层级 |

### 2.2 字体、间距、圆角、阴影

- 字体栈：`"Inter", "Segoe UI", "Microsoft YaHei"`；正文 12.5–13px，页标题 1.72rem，指标值 1.52rem，注释 0.73–0.78rem。
- 数值统一 `font-variant-numeric: tabular-nums`，表格与指标右对齐不抖动。
- 圆角：卡片 16px、面板 12px、控件 8px；阴影只有两级（`0 1px 2px rgba(15,23,42,.05)` 与 `0 8px 24px -16px rgba(15,23,42,.28)`），hover 才升级。
- 间距：主容器左右 <40px 内边距按断点收敛；卡片内 `14–16px`；区块间距 `1.1rem`。

### 2.3 组件 API

| 组件 | 作用 |
|---|---|
| `setup_page(title, icon)` | `set_page_config` + 注入全局 CSS + 侧栏品牌卡 |
| `page_header(title, subtitle, chips, eyebrow)` | 英文眉标 + 页标题 + 副标题 + 右侧状态 chip |
| `section(title, subtitle)` | 区块标题：3px 竖条 + 主标题 + 说明 |
| `panel()` | 返回带边框的白卡容器（统一 padding / 圆角 / 描边） |
| `kpi_cards(items, cols)` | 指标卡：label / value / hint，超 13 字自动降字号，数值不换行 |
| `table(df, height, column_config)` | 表格封装：`width="stretch"`、隐藏索引、`height` 为 None 时不传参 |
| `empty_state` / `error_state` / `note(tone)` / `footer` / `guard(df)` | 空态、错误态、提示条、页脚、数据守卫 |
| `style_fig` / `show(fig, height)` | 图表主题：透明底、细网格 `#EEF2F7`、条形圆角 4、统一 hover 与图例 |
| `pad_xaxis(fig, values)` | 为条外数值预留右侧空间，杜绝文字被绘图区裁切 |
| `pipeline_flow(nodes)` | 横向血缘链路卡片（替代 Sankey，避免节点标签重叠） |
| `dual_axis_layout(fig, l, r, right_range)` | 双轴布局（含右轴显式范围，避免环比点被挤到边缘） |
| `fmt_int / fmt_float / fmt_money / fmt_pct / dt_short` | 统一数字与时间格式，时间压成 `%m-%d %H:%M` 防表格撑宽 |

### 2.4 主题与导航

- `.streamlit/config.toml`：`base=light`、主色 `#2563EB`、页面底 `#F6F8FB`、卡片底 `#FFFFFF`、`toolbarMode=minimal`。
- 侧栏：品牌卡（仓库 / 计算引擎 / 数据来源）+「导航 · NAVIGATION」小标题 + hover 浅蓝 + 当前页蓝色胶囊。
- 顶部：隐藏 toolbar 动作区与主菜单，只保留侧栏开合按钮，避免误伤导航（曾因隐藏整个 toolbar 导致侧栏塌成 1px）。

## 三、逐页改造清单

| 页面 | 主要改造 |
|---|---|
| 首页总览 | 页头 3 个状态 chip（数据区间 / 四层 / 引擎）；8 张指标卡两行四列；新增「关键业务结论」白卡（5 条由 ADS 实时推导）；日期筛选条 + 日趋势双轴；小时节律、区域 Top10、月度趋势与环比、工作日 vs 周末（拆成两栏小图，避免双轴抢占） |
| 数据管理 | 数据集注册改「属性 / 内容」两列（原 5 列横向溢出）；导入批次去重后汇总 3 张指标卡；原始文件校验去掉无数据的空列并加口径说明；表结构浏览保留真实 schema |
| ETL 任务 | 4 张输入/输出/隔离/去重指标卡；任务表去掉 `task_id` 并压缩时间；异常原因分布 + 原始字段空值并排；清洗规则清单列宽收敛；数量守恒提示条改 success 色 |
| 数据仓库 | 4 张仓库口径指标卡；5 张分层卡按 ODS→DWD→DWS→ADS→隔离区 固定排序、顶部色条、小体积用 KB 显示；分层明细表；数据血缘改为 6 节点链路卡（源文件→ODS→DWD→DWS→ADS→服务与看板）；存储占用改横向条形避免近零柱不可见；表结构浏览 + 数据字典折叠 |
| SQL 分析中心 | 4 张执行指标卡；查询清单支持按层筛选、状态中文化、时间压缩；查询详情 4 张指标卡 + 结果表 + 横向滚动提示 + CSV 下载 + SQL 原文折叠 |
| 时空分析 | 筛选白卡（日期 / 日类型 / 行政区）；周×小时热力图；区域 Top20（条外数值 + 营收色标 + 占比悬停）；时段结构条形 + 峰值提示；工作日/周末均速；行政区流向矩阵；热门 OD Top15 表 |
| 数据质量 | 4 张检查指标卡 + 运行编号说明；检查明细表状态中文化；各层通过率改「通过/总数」标签；异常结构横条（悬停带占比）；历史运行记录 |
| 性能与监控 | 4 张中位数口径指标卡（脚注写明 3 次中位数 + 峰值内存）；基准明细表；耗时 / 内存对比分组柱；倍率表（去掉空列，列名显式）；任务执行耗时横向条；运行环境实时状态 4 卡；任务汇总（时间压缩） |
| 项目说明 | 4 张规模指标卡；项目定位、技术栈、分层职责、运行方式、已知限制分区呈现，代码块浅底 |

## 四、本轮修掉的真实缺陷

| # | 现象 | 根因 | 处理 |
|---|---|---|---|
| 1 | 侧栏塌成 1px、展开按钮 0×0 | CSS 隐藏了整个 `stToolbar` | 只隐藏 `stToolbarActions` / `stMainMenu` / `stStatusWidget` |
| 2 | 数据仓库页整块红色 traceback | 重写 import 时漏了 `show` | 补 import；截图脚本新增 `stException` 文本采集 |
| 3 | `st.dataframe(height=None)` 抛 `StreamlitInvalidHeightError` | 组件透传 None | `table()` 仅在 height 非 None 时传入 |
| 4 | 质量页异常结构图 `NameError: fmt_int` | 改 import 时删掉了 | 补回并统一用 `pad_xaxis` |
| 5 | 仓库页 `NameError: MUTED` / `KeyError: 'tables'` | 分层卡内联样式取色、血缘取列口径错 | 恢复 `MUTED`；血缘数值改从 `agg` 取层聚合 |
| 6 | 仓库页 `NameError: pad_xaxis` | 新增组件未导入 | 补 import |
| 7 | 区域 Top10 / 异常结构条形数值被右边界裁切 | 条外文字未预留空间 | 新增 `pad_xaxis`（范围 ×1.18~1.3） |
| 8 | 月度趋势 X 轴出现 `Dec 31 2023 / Jan 14` 日期刻度 | Plotly 把 `2024-01` 当日期型 | `xaxis type="category"`；环比改散点 + 图下口径说明，去掉穿图的斜线 |
| 9 | 工作日 vs 周末第二根柱被右轴覆盖 | 双轴同图宽度冲突 | 拆成「日均行程量 / 平均速度」两栏小图，各自独立轴 |
| 10 | 数据仓库血缘 Sankey 节点标签重叠 | 8 节点在 570px 内排不开 | 改为 6 节点 HTML 链路卡，数值与文件量写在节点内 |
| 11 | 各层存储柱状图 DWS/ADS 显示 0.0 | 单文件聚合表体积极小 | 改横向条形 + `<0.1 MB` 用 KB 展示 + 口径说明 |
| 12 | 倍率表右侧多出空白列、时间带微秒 | 透视表列名重写不匹配、未压缩时间 | 显式构造 4 列 + `dt_short` |
| 13 | 数据集注册表 5 列横向溢出、校验表两列全空 | 宽表直出、报告无 `pickup_range` | 改两列键值表；删除无数据列并加说明 |

## 五、回归与验收

| 验收项 | 结果 |
|---|---|
| 自动化测试 `pytest -q` | **66 passed**（含 session 级真实 SparkSession；日志 `logs/pytest_ui_upgrade.out`） |
| 页面级体检 `reports/ui_layout_check.json` | 9 页 `errs` 全空、`overflow` 全空、`scrollW` 等于视口宽度（1600 / 1280） |
| 图表渲染 | 首页 6 图、ETL 1 图、仓库 1 图、时空 5 图、质量 2 图、性能 3 图，空态 0 |
| 桌面分辨率 | 1600×1000 与 1600×2400（整页）两套截图逐张目检通过 |
| 窄屏 | 1280×900 逐页截图，无横向溢出，KPI 四列仍可读 |
| 数据一致性 | 页面数值与 `metadata/utdw.db` 中 `ads_*` / `quality_results` / `performance_results` 一致（9,184,665 行、$252.3M、22/22、5.82× 与 1.58×） |

截图目录：
- `reports/screenshots/`：改造前基线（711×844）
- `reports/screenshots_v2/`：改造后 1600×1000 视口 + `tall/`（1600×2400 整页）+ `narrow1280/`（1280×900）
- `reports/ui_compare/`：逐页前后对比 + `00_九页总览.png`

## 六、复现方式

```bash
# 1) 启动看板（改过 dashboard 代码必须重启，Streamlit 不热更新已导入模块）
python scripts/start_app.py --headless          # http://localhost:8501

# 2) 截图 + 布局体检（驱动本机 Edge，不下载浏览器内核）
python scripts/capture_dashboard.py --width 1600 --height 1000 --out reports/screenshots_v2
python scripts/capture_dashboard.py --width 1600 --height 2400 --out reports/screenshots_v2/tall
python scripts/capture_dashboard.py --width 1280 --height 900  --out reports/screenshots_v2/narrow1280

# 3) 生成前后对比图
python scripts/make_ui_compare.py

# 4) 回归测试
python -m pytest -q
```

Windows 下运行前需设置 `PYTHONUTF8=1` 与 `PYTHONPATH` 为项目根，否则 `ModuleNotFoundError: No module named 'spark'`。
