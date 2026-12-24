"""看板设计系统：统一配色 / 字体 / 间距 / 圆角 / 阴影，以及页头、指标卡、面板、表格、空态等组件。

设计原则
--------
1. 单一数据面（白卡）+ 浅灰底，形成企业级 BI 的层次感；
2. 只用一组品牌色（蓝为主、青为辅），红/橙仅用于异常与告警；
3. 所有卡片、面板、表格共享同一套圆角（16/12/8）与阴影（1px 边界 + 极淡投影）；
4. 组件函数只负责“渲染”，不改变任何数据查询逻辑。
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ------------------------------------------------------------------ tokens
FONT = '"Inter", "Segoe UI", "Microsoft YaHei", -apple-system, "Helvetica Neue", sans-serif'

ACCENT = "#2563EB"
ACCENT_SOFT = "#EAF1FF"
ACCENT_DARK = "#0B2545"
TEAL = "#0E9F9F"
AMBER = "#D97706"
DANGER = "#DC2626"
SUCCESS = "#0E9F6E"
GRAY = "#64748B"
MUTED = "#7C8AA0"
TEXT = "#0F172A"
TEXT_2 = "#475569"
BORDER = "#E4E9F2"
LIGHT = "#F6F8FB"
SURFACE = "#FFFFFF"

COLOR_SEQ = ["#2563EB", "#0E9F9F", "#D97706", "#7C3AED", "#DC2626", "#0E9F6E",
             "#6366F1", "#F97316"]

PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}
CHART_WIDTH = "stretch"

# ------------------------------------------------------------------ css
_CSS = """
<style>
:root{
  --utdw-bg:#F6F8FB; --utdw-surface:#FFFFFF; --utdw-surface-2:#FAFBFD;
  --utdw-border:#E4E9F2; --utdw-border-strong:#D3DAE6;
  --utdw-text:#0F172A; --utdw-text-2:#475569; --utdw-muted:#7C8AA0;
  --utdw-accent:#2563EB; --utdw-accent-soft:#EAF1FF; --utdw-accent-dark:#0B2545;
  --utdw-teal:#0E9F9F; --utdw-amber:#D97706; --utdw-danger:#DC2626; --utdw-success:#0E9F6E;
  --utdw-r-lg:16px; --utdw-r-md:12px; --utdw-r-sm:8px;
  --utdw-shadow-sm:0 1px 2px rgba(15,23,42,.05);
  --utdw-shadow-md:0 8px 24px -16px rgba(15,23,42,.28);
  --utdw-font:"Inter","Segoe UI","Microsoft YaHei",-apple-system,"Helvetica Neue",sans-serif;
}

/* ---------------- 基础排版 ---------------- */
html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"]{
  font-family:var(--utdw-font);
}
.stApp, [data-testid="stAppViewContainer"]{background:var(--utdw-bg);}
[data-testid="stHeader"]{background:transparent;border-bottom:none;}
/* 保留侧边栏展开按钮（位于 toolbar 内），仅隐藏 Deploy / 主菜单等右向操作 */
[data-testid="stToolbar"]{background:transparent;}
[data-testid="stToolbarActions"]{display:none!important;}
[data-testid="stMainMenu"]{display:none!important;}
[data-testid="stStatusWidget"]{display:none!important;}
[data-testid="stDecoration"]{display:none;}
footer{visibility:hidden;height:0;}
[data-testid="stMainBlockContainer"], .block-container{
  padding-top:1.4rem;padding-bottom:2.6rem;max-width:1480px;
}
h1,h2,h3,h4,h5{color:var(--utdw-text);font-weight:650;letter-spacing:-.01em;}
p, li, span, div{color:var(--utdw-text-2);}
a{color:var(--utdw-accent);}
code, pre{font-family:"JetBrains Mono","Cascadia Mono",Consolas,monospace;}

/* ---------------- 侧边栏 ---------------- */
[data-testid="stSidebar"]{
  background:var(--utdw-surface);border-right:1px solid var(--utdw-border);
  box-shadow:1px 0 0 rgba(15,23,42,.02);
}
[data-testid="stSidebarNav"]{padding-top:.55rem;}
[data-testid="stSidebarNav"] > div > div:first-child{display:none;}
[data-testid="stSidebarNav"]::before{
  content:"导航 · NAVIGATION";display:block;font-size:.68rem;letter-spacing:.1em;
  color:var(--utdw-muted);padding:0 0 .4rem 14px;
}
[data-testid="stSidebarNav"] a{
  color:var(--utdw-text-2);border-radius:10px;margin:2px 8px;padding:4px 10px;
  font-size:.9rem;transition:background .15s ease,color .15s ease;
}
[data-testid="stSidebarNav"] a:hover{background:var(--utdw-accent-soft);color:var(--utdw-accent);}
[data-testid="stSidebarNav"] a[aria-current="page"]{
  background:var(--utdw-accent);color:#fff;font-weight:600;
}
[data-testid="stSidebarNav"] a[aria-current="page"]:hover{color:#fff;}

/* ---------------- 卡片面板（st.container(border=True)） ---------------- */
[data-testid="stVerticalBlockBorderWrapper"]{
  background:var(--utdw-surface);
  border:1px solid var(--utdw-border);
  border-radius:var(--utdw-r-lg);
  box-shadow:var(--utdw-shadow-sm);
  padding:1rem 1.15rem 1.1rem 1.15rem;
  transition:box-shadow .18s ease;
}
[data-testid="stVerticalBlockBorderWrapper"]:hover{box-shadow:var(--utdw-shadow-md);}

/* ---------------- 控件 ---------------- */
[data-testid="stDateInput"] div[data-baseweb="input"],
[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
[data-testid="stTextInput"] div[data-baseweb="input"]{
  border-radius:var(--utdw-r-sm);border-color:var(--utdw-border-strong);
  background:var(--utdw-surface);box-shadow:none;
}
[data-testid="stDateInput"]{max-width:340px;}
[data-testid="stSelectbox"]{max-width:420px;}
[data-testid="stSelectbox"] div[data-baseweb="select"] > div:hover{border-color:var(--utdw-accent);}
label[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] p{
  font-size:.8rem;color:var(--utdw-muted);font-weight:500;
}
[data-testid="stDownloadButton"] button, [data-testid="stBaseButton-secondary"]{
  border-radius:var(--utdw-r-sm);border-color:var(--utdw-border-strong);font-weight:500;
}
[data-testid="stExpander"]{
  border:1px solid var(--utdw-border);border-radius:var(--utdw-r-md);
  background:var(--utdw-surface);box-shadow:var(--utdw-shadow-sm);margin-bottom:.6rem;
}
[data-testid="stExpander"] summary{font-size:.88rem;font-weight:550;color:var(--utdw-text);}

/* ---------------- 表格 ---------------- */
[data-testid="stDataFrame"]{
  border:1px solid var(--utdw-border);border-radius:var(--utdw-r-md);
  overflow:hidden;box-shadow:var(--utdw-shadow-sm);background:var(--utdw-surface);
}

/* ---------------- 提示 ---------------- */
[data-testid="stAlert"]{border-radius:var(--utdw-r-md);border:1px solid var(--utdw-border);}

/* ---------------- 自定义组件 ---------------- */
.utdw-ph{margin:0 0 1.15rem 0;}
.utdw-ph__eyebrow{
  display:flex;align-items:center;gap:6px;font-size:.74rem;letter-spacing:.06em;
  color:var(--utdw-muted);text-transform:uppercase;margin-bottom:6px;
}
.utdw-ph__eyebrow .utdw-dot{
  width:6px;height:6px;border-radius:50%;background:var(--utdw-accent);display:inline-block;
}
.utdw-ph__row{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;flex-wrap:wrap;}
.utdw-ph__title{
  font-size:1.72rem;font-weight:700;color:var(--utdw-text);margin:0;line-height:1.22;
  letter-spacing:-.02em;
}
.utdw-ph__sub{font-size:.86rem;color:var(--utdw-muted);margin:6px 0 0 0;line-height:1.6;max-width:900px;}
.utdw-ph__chips{display:flex;gap:8px;flex-wrap:wrap;padding-bottom:2px;}
.utdw-chip{
  display:inline-flex;align-items:center;gap:5px;background:var(--utdw-surface);
  border:1px solid var(--utdw-border);border-radius:999px;padding:4px 11px;
  font-size:.76rem;color:var(--utdw-text-2);box-shadow:var(--utdw-shadow-sm);
  white-space:nowrap;
}
.utdw-chip b{color:var(--utdw-text);font-weight:600;}
.utdw-chip.is-accent{background:var(--utdw-accent-soft);border-color:#D5E2FF;color:var(--utdw-accent);}

.utdw-kpi{
  background:var(--utdw-surface);border:1px solid var(--utdw-border);
  border-radius:var(--utdw-r-lg);box-shadow:var(--utdw-shadow-sm);
  padding:14px 16px 13px 16px;height:100%;display:flex;flex-direction:column;gap:3px;
  transition:box-shadow .18s ease,transform .18s ease;
}
.utdw-kpi:hover{box-shadow:var(--utdw-shadow-md);transform:translateY(-1px);}
.utdw-kpi__label{
  font-size:.77rem;letter-spacing:.03em;color:var(--utdw-muted);font-weight:500;
  display:flex;align-items:center;gap:5px;min-height:1.1rem;
}
.utdw-kpi__value{
  font-size:1.52rem;font-weight:700;color:var(--utdw-text);line-height:1.28;
  font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
}
.utdw-kpi__value.is-text{font-size:1.06rem;letter-spacing:.01em;}
.utdw-kpi__value.is-small{font-size:1.24rem;}
.utdw-kpi__foot{font-size:.75rem;color:var(--utdw-text-2);line-height:1.45;margin-top:1px;}
.utdw-kpi__foot .utdw-up{color:var(--utdw-success);font-weight:600;}
.utdw-kpi__foot .utdw-down{color:var(--utdw-danger);font-weight:600;}
.utdw-kpi__foot .utdw-flat{color:var(--utdw-muted);font-weight:600;}

.utdw-sec{display:flex;gap:9px;align-items:flex-start;margin:.15rem 0 .7rem 0;}
.utdw-sec__bar{width:3px;height:15px;border-radius:2px;background:var(--utdw-accent);margin-top:3px;flex:0 0 3px;}
.utdw-sec__title{font-size:.97rem;font-weight:650;color:var(--utdw-text);line-height:1.35;}
.utdw-sec__sub{font-size:.78rem;color:var(--utdw-muted);margin-top:3px;line-height:1.55;}

.utdw-empty{
  border:1px dashed var(--utdw-border-strong);border-radius:var(--utdw-r-md);
  background:var(--utdw-surface-2);padding:1.4rem 1.2rem;text-align:center;
}
.utdw-empty__icon{font-size:1.5rem;opacity:.6;display:block;margin-bottom:6px;}
.utdw-empty__title{font-size:.9rem;font-weight:600;color:var(--utdw-text);}
.utdw-empty__hint{font-size:.8rem;color:var(--utdw-muted);margin-top:4px;line-height:1.55;}

.utdw-note{
  border-left:3px solid var(--utdw-accent);background:var(--utdw-surface);
  border-radius:var(--utdw-r-sm);padding:.7rem .95rem;font-size:.8rem;line-height:1.65;
  color:var(--utdw-text-2);box-shadow:var(--utdw-shadow-sm);margin-top:.35rem;
}
.utdw-note.is-warn{border-left-color:var(--utdw-amber);}
.utdw-note.is-danger{border-left-color:var(--utdw-danger);}
.utdw-note.is-success{border-left-color:var(--utdw-success);}

.utdw-layer{
  background:var(--utdw-surface);border:1px solid var(--utdw-border);
  border-radius:var(--utdw-r-md);padding:12px 14px;height:100%;
  display:flex;flex-direction:column;gap:4px;border-top:3px solid var(--utdw-accent);
}
.utdw-layer.l-dwd{border-top-color:#0E9F9F;}
.utdw-layer.l-dws{border-top-color:#D97706;}
.utdw-layer.l-ads{border-top-color:#7C3AED;}
.utdw-layer.l-quarantine{border-top-color:#DC2626;}
.utdw-layer__name{font-size:.82rem;font-weight:650;color:var(--utdw-text);display:flex;justify-content:space-between;align-items:center;}
.utdw-layer__rows{font-size:1.18rem;font-weight:700;color:var(--utdw-text);font-variant-numeric:tabular-nums;}
.utdw-layer__meta{font-size:.74rem;color:var(--utdw-muted);line-height:1.5;}

.utdw-side{
  background:var(--utdw-surface-2);border:1px solid var(--utdw-border);
  border-radius:var(--utdw-r-md);padding:11px 12px;margin:10px 2px 6px 2px;
}
.utdw-side__brand{font-size:.9rem;font-weight:700;color:var(--utdw-text);letter-spacing:-.01em;}
.utdw-side__sub{font-size:.73rem;color:var(--utdw-muted);margin-top:2px;line-height:1.5;}
.utdw-side__row{display:flex;justify-content:space-between;font-size:.72rem;color:var(--utdw-muted);margin-top:6px;}
.utdw-side__row b{color:var(--utdw-text-2);font-weight:600;}
.utdw-side__sep{height:1px;background:var(--utdw-border);margin:9px 0 2px 0;}

.utdw-footer{
  display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:center;
  border-top:1px solid var(--utdw-border);margin-top:1.5rem;padding-top:.7rem;
  font-size:.74rem;color:var(--utdw-muted);
}

.utdw-flow{display:flex;align-items:stretch;gap:4px;flex-wrap:wrap;margin:.1rem 0 .2rem 0;}
.utdw-flow__node{
  flex:1 1 0;min-width:130px;background:var(--utdw-surface-2);
  border:1px solid var(--utdw-border);border-top:3px solid var(--utdw-accent);
  border-radius:var(--utdw-r-md);padding:10px 12px 11px 12px;
}
.utdw-flow__tag{font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;color:var(--utdw-muted);font-weight:600;}
.utdw-flow__rows{font-size:1.05rem;font-weight:700;color:var(--utdw-text);font-variant-numeric:tabular-nums;line-height:1.35;}
.utdw-flow__meta{font-size:.73rem;color:var(--utdw-muted);line-height:1.45;margin-top:2px;}
.utdw-flow__arrow{
  flex:0 0 16px;display:flex;align-items:center;justify-content:center;
  color:var(--utdw-border-strong);font-size:.9rem;
}

/* ---------------- 响应式 ---------------- */
@media (max-width:1440px){
  .utdw-kpi__value{font-size:1.4rem;}
}
@media (max-width:1200px){
  .utdw-ph__title{font-size:1.5rem;}
  .utdw-kpi__value{font-size:1.28rem;}
  .utdw-kpi{padding:12px 13px;}
}
@media (max-width:900px){
  [data-testid="stMainBlockContainer"]{padding-left:.9rem;padding-right:.9rem;}
  .utdw-ph__row{flex-direction:column;align-items:flex-start;gap:8px;}
  .utdw-ph__title{font-size:1.4rem;}
  .utdw-kpi__value{font-size:1.2rem;}
  .utdw-kpi__value.is-text{font-size:.98rem;}
  .utdw-flow__arrow{display:none;}
  .utdw-flow__node{min-width:44%;}
}
</style>
"""

_BRAND = """
<div class="utdw-side">
  <div class="utdw-side__brand">城市交通大数据仓库</div>
  <div class="utdw-side__sub">Urban Transportation DW &amp; Analytics</div>
  <div class="utdw-side__sep"></div>
  <div class="utdw-side__row"><span>数据仓库</span><b>ODS → DWD → DWS → ADS</b></div>
  <div class="utdw-side__row"><span>计算引擎</span><b>PySpark 4.0.5</b></div>
  <div class="utdw-side__row"><span>数据来源</span><b>NYC TLC 官方公开数据</b></div>
</div>
"""


# ------------------------------------------------------------------ 基础
def _esc(text: object) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def setup_page(title: str, icon: str = "🚕") -> None:
    st.set_page_config(page_title=f"{title} | 城市交通大数据平台", page_icon=icon,
                       layout="wide", initial_sidebar_state="expanded")
    st.markdown(_CSS, unsafe_allow_html=True)
    st.sidebar.markdown(_BRAND, unsafe_allow_html=True)
    st.sidebar.caption("只读指标服务 · 数据更新以流水线运行为准")


def page_header(title: str, subtitle: str, chips: list[str] | None = None,
                eyebrow: str = "Urban Transportation DW") -> None:
    chip_html = ""
    if chips:
        chip_html = '<div class="utdw-ph__chips">' + "".join(
            f'<span class="utdw-chip{" is-accent" if i == 0 else ""}">{c}</span>'
            for i, c in enumerate(chips)) + "</div>"
    st.markdown(
        f'<div class="utdw-ph">'
        f'<div class="utdw-ph__eyebrow"><span class="utdw-dot"></span>{_esc(eyebrow)}'
        f'<span style="color:#CBD5E1">/</span>{_esc(title)}</div>'
        f'<div class="utdw-ph__row"><div>'
        f'<div class="utdw-ph__title">{_esc(title)}</div>'
        f'<div class="utdw-ph__sub">{subtitle}</div></div>{chip_html}</div></div>',
        unsafe_allow_html=True)


def hero(title: str, subtitle: str) -> None:
    """兼容旧调用：等价于 page_header。"""
    page_header(title, subtitle)


def section(title: str, subtitle: str = "") -> None:
    st.markdown(
        f'<div class="utdw-sec"><div class="utdw-sec__bar"></div><div>'
        f'<div class="utdw-sec__title">{_esc(title)}</div>'
        + (f'<div class="utdw-sec__sub">{_esc(subtitle)}</div>' if subtitle else "")
        + "</div></div>",
        unsafe_allow_html=True)


def panel():
    """白卡面板：with panel(): ..."""
    return st.container(border=True)


# ------------------------------------------------------------------ 格式化
def fmt_int(v) -> str:
    try:
        return f"{int(round(float(v))):,}"
    except (TypeError, ValueError):
        return "—"


def fmt_float(v, digits: int = 2, suffix: str = "") -> str:
    try:
        return f"{float(v):,.{digits}f}{suffix}"
    except (TypeError, ValueError):
        return "—"


def fmt_money(v) -> str:
    """金额紧凑显示，避免 KPI 卡换行：≥1 百万显示 $xxx.xM，其余保留千分位。"""
    try:
        value = float(v)
    except (TypeError, ValueError):
        return "—"
    if abs(value) >= 1e6:
        return f"${value / 1e6:,.1f}M"
    return f"${value:,.0f}"


def fmt_pct(v, digits: int = 1) -> str:
    return fmt_float(v, digits, "%")


def dt_short(series, pattern: str = "%m-%d %H:%M") -> pd.Series:
    """把时间戳列压缩成短格式，避免表格被毫秒/微秒字符串撑宽。"""
    raw = pd.Series(series).astype(str)
    parsed = pd.to_datetime(series, errors="coerce")
    return parsed.dt.strftime(pattern).fillna(raw.str.slice(0, 16))


# ------------------------------------------------------------------ 指标卡
def kpi_cards(items: list[dict], cols: int = 4) -> None:
    """items: [{'label','value','hint'}]，可选 'delta'（已格式化的变化描述）与 'tone'。"""
    for start in range(0, len(items), cols):
        row = st.columns(cols, gap="small")
        for col, item in zip(row, items[start:start + cols]):
            value = str(item.get("value", "—"))
            value_len = len(value)
            cls = " is-text" if value_len > 13 else (" is-small" if value_len > 9 else "")
            foot = item.get("hint", "")
            delta = item.get("delta")
            if delta:
                tone = item.get("tone", "flat")
                foot = (f'<span class="utdw-{tone}">{_esc(delta)}</span>'
                        + (f" · {foot}" if foot else ""))
            with col:
                st.markdown(
                    f'<div class="utdw-kpi">'
                    f'<div class="utdw-kpi__label">{_esc(item["label"])}</div>'
                    f'<div class="utdw-kpi__value{cls}" title="{_esc(value)}">{_esc(value)}</div>'
                    f'<div class="utdw-kpi__foot">{foot}</div></div>',
                    unsafe_allow_html=True,
                )


# ------------------------------------------------------------------ 状态
def empty_state(title: str = "暂无数据", hint: str = "", icon: str = "📭") -> None:
    st.markdown(
        f'<div class="utdw-empty"><span class="utdw-empty__icon">{icon}</span>'
        f'<div class="utdw-empty__title">{_esc(title)}</div>'
        f'<div class="utdw-empty__hint">{_esc(hint)}</div></div>',
        unsafe_allow_html=True)


def error_state(title: str, hint: str = "", icon: str = "⚠️") -> None:
    st.markdown(
        f'<div class="utdw-empty" style="border-color:#FECACA;background:#FEF2F2">'
        f'<span class="utdw-empty__icon">{icon}</span>'
        f'<div class="utdw-empty__title" style="color:#B91C1C">{_esc(title)}</div>'
        f'<div class="utdw-empty__hint">{_esc(hint)}</div></div>',
        unsafe_allow_html=True)


def note(text: str, tone: str = "info") -> None:
    cls = f" is-{tone}" if tone != "info" else ""
    st.markdown(f'<div class="utdw-note{cls}">{text}</div>', unsafe_allow_html=True)


def footer(text: str = "Urban Transportation Big Data Warehouse · 数据来源 NYC TLC 官方公开数据 · "
                       "指标由 PySpark 计算并经 SQLite 服务表提供") -> None:
    st.markdown(
        f'<div class="utdw-footer"><span>{_esc(text)}</span>'
        f'<span>ODS · DWD · DWS · ADS 四层仓库</span></div>',
        unsafe_allow_html=True)


def guard(df: pd.DataFrame, message: str = "暂无数据，请先运行 ETL 与 ADS 构建脚本") -> bool:
    if df is None or len(df) == 0:
        empty_state("暂无数据", message)
        return False
    return True


# ------------------------------------------------------------------ 表格
def table(df, height: int | None = None, column_config: dict | None = None, key: str | None = None):
    kwargs: dict = {}
    if height is not None:
        kwargs["height"] = height
    st.dataframe(df, width=CHART_WIDTH, hide_index=True, column_config=column_config,
                 key=key, **kwargs)


# ------------------------------------------------------------------ 图表
def style_fig(fig: go.Figure, height: int = 360, title: str | None = None) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=6, r=6, t=44 if title else 16, b=6),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12.5, color=TEXT_2),
        colorway=COLOR_SEQ,
        barcornerradius=4,
        bargap=0.32,
        bargroupgap=0.14,
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=BORDER,
                        font=dict(family=FONT, size=12, color=TEXT)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=11.5, color=MUTED)),
    )
    if title:
        fig.update_layout(title=dict(text=title, x=0, xanchor="left", y=0.98,
                                     font=dict(family=FONT, size=13, color=TEXT)))
    fig.update_xaxes(showgrid=False, showline=True, linecolor=BORDER, linewidth=1,
                     ticks="outside", tickcolor=BORDER, ticklen=4,
                     zeroline=False, automargin=True,
                     tickfont=dict(size=11.5, color=MUTED),
                     title_font=dict(size=11.5, color=MUTED))
    fig.update_yaxes(showgrid=True, gridcolor="#EEF2F7", gridwidth=1, zeroline=False,
                     showline=False, automargin=True,
                     tickfont=dict(size=11.5, color=MUTED),
                     title_font=dict(size=11.5, color=MUTED))
    return fig


def show(fig: go.Figure, height: int = 360, title: str | None = None) -> None:
    st.plotly_chart(style_fig(fig, height, title), width=CHART_WIDTH, config=PLOTLY_CONFIG)


def ranking_bar(df: pd.DataFrame, label_col: str, value_col: str, x_title: str = "",
                height: int = 360, color=TEAL, color_values: str | None = None,
                colorscale: str = "Teal", text_fmt=fmt_int,
                color_title: str = "", colorbar: bool = False) -> go.Figure:
    """横向排名条形图：条长=value，颜色可映射第二指标（默认不画色标，数值进悬停）。"""
    custom = df[color_values] if color_values is not None else None
    if color_values is not None:
        marker = dict(color=df[color_values], colorscale=colorscale,
                      showscale=colorbar,
                      colorbar=dict(title=color_title, thickness=10, outlinewidth=0,
                                    tickfont=dict(size=10.5), x=1.015, len=0.9))
    else:
        marker = dict(color=color)
    hover = "%{y}<br>" + (x_title or value_col) + "：%{x:,}"
    if color_values is not None:
        hover += "<br>" + (color_title or color_values) + "：%{customdata:,}"
    fig = go.Figure(go.Bar(
        x=df[value_col], y=df[label_col], orientation="h", marker=marker,
        customdata=custom,
        text=[text_fmt(v) for v in df[value_col]], textposition="outside",
        hovertemplate=hover + "<extra></extra>",
    ))
    pad_xaxis(fig, df[value_col])
    fig.update_layout(xaxis=dict(title=x_title), yaxis=dict(title="", autorange="reversed"),
                      margin=dict(r=64 if colorbar else 12))
    return fig


def pad_xaxis(fig: go.Figure, values, frac: float = 1.18, tickformat: str = ",") -> go.Figure:
    """为横向条形图的条外文字预留右侧空间，避免文字被绘图区裁切。"""
    series = pd.Series(values).dropna()
    if len(series) == 0:
        return fig
    vmax = float(series.max())
    if vmax <= 0:
        return fig
    fig.update_xaxes(range=[0, vmax * frac], tickformat=tickformat)
    return fig


def pipeline_flow(nodes: list[dict]) -> None:
    """横向数据血缘链路：nodes=[{tag, value, meta, color}]"""
    parts: list[str] = []
    for i, node in enumerate(nodes):
        if i:
            parts.append('<div class="utdw-flow__arrow">→</div>')
        parts.append(
            f'<div class="utdw-flow__node" style="border-top-color:{node.get("color", ACCENT)}">'
            f'<div class="utdw-flow__tag">{_esc(node.get("tag", ""))}</div>'
            f'<div class="utdw-flow__rows">{_esc(node.get("value", ""))}</div>'
            f'<div class="utdw-flow__meta">{_esc(node.get("meta", ""))}</div></div>')
    st.markdown('<div class="utdw-flow">' + "".join(parts) + "</div>", unsafe_allow_html=True)


def dual_axis_layout(fig: go.Figure, left_title: str, right_title: str,
                     right_range: list | None = None) -> go.Figure:
    fig.update_layout(
        yaxis=dict(title=left_title, showgrid=True, gridcolor="#EEF2F7", zeroline=False),
        yaxis2=dict(title=right_title, overlaying="y", side="right", showgrid=False,
                    zeroline=False, tickfont=dict(size=11.5, color=MUTED),
                    title_font=dict(size=11.5, color=MUTED),
                    range=right_range),
    )
    return fig
