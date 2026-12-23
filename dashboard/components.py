"""看板公共组件：统一视觉规范、指标卡、图表主题、空数据保护。"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ACCENT = "#1F6FEB"
ACCENT_DARK = "#0B2545"
TEAL = "#0EA5A4"
AMBER = "#F59E0B"
GRAY = "#64748B"
LIGHT = "#F4F6FA"
COLOR_SEQ = ["#1F6FEB", "#0EA5A4", "#F59E0B", "#7C3AED", "#EF4444", "#10B981",
             "#6366F1", "#F97316"]

CSS = f"""
<style>
    .main .block-container {{ padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1400px; }}
    h1, h2, h3 {{ color: {ACCENT_DARK}; letter-spacing: 0.2px; }}
    .hero {{
        background: linear-gradient(120deg, {ACCENT_DARK} 0%, {ACCENT} 60%, {TEAL} 100%);
        padding: 1.5rem 1.9rem; border-radius: 16px; color: #fff; margin-bottom: 1.2rem;
    }}
    .hero h1 {{ color: #fff; font-size: 1.7rem; margin: 0 0 .35rem 0; }}
    .hero p {{ margin: 0; opacity: .92; font-size: .92rem; line-height: 1.6; }}
    .kpi {{
        background: #fff; border: 1px solid #E3E8F0; border-radius: 14px;
        padding: 1rem 1.1rem; box-shadow: 0 2px 8px rgba(15,37,66,.06); height: 100%;
    }}
    .kpi .label {{ color: {GRAY}; font-size: .82rem; letter-spacing: .3px; }}
    .kpi .value {{ color: {ACCENT_DARK}; font-size: 1.5rem; font-weight: 700; margin-top: .3rem; }}
    .kpi .hint {{ color: {TEAL}; font-size: .78rem; margin-top: .25rem; }}
    .section-title {{ font-size: 1.05rem; font-weight: 700; color: {ACCENT_DARK};
                      margin: .6rem 0 .2rem 0; }}
    .section-sub {{ color: {GRAY}; font-size: .82rem; margin-bottom: .5rem; }}
    .note {{ background: {LIGHT}; border-left: 3px solid {ACCENT}; padding: .7rem 1rem;
             border-radius: 6px; color: #334155; font-size: .86rem; line-height: 1.6; }}
    div[data-testid="stMetricValue"] {{ color: {ACCENT_DARK}; }}
</style>
"""


def setup_page(title: str, icon: str = "🚕") -> None:
    st.set_page_config(page_title=f"{title} | 城市交通大数据平台", page_icon=icon,
                       layout="wide", initial_sidebar_state="expanded")
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',
                unsafe_allow_html=True)


def section(title: str, subtitle: str = "") -> None:
    st.markdown(f'<div class="section-title">{title}</div>'
                + (f'<div class="section-sub">{subtitle}</div>' if subtitle else ""),
                unsafe_allow_html=True)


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
    """金额紧凑显示，避免 KPI 卡换行：≥1 亿显示 $xxx.xM，其余保留千分位。"""
    try:
        value = float(v)
    except (TypeError, ValueError):
        return "—"
    if abs(value) >= 1e6:
        return f"${value / 1e6:,.1f}M"
    return f"${value:,.0f}"


def kpi_cards(items: list[dict], cols: int = 4) -> None:
    """items: [{'label','value','hint'}]，按行渲染指标卡。"""
    for start in range(0, len(items), cols):
        row = st.columns(cols)
        for col, item in zip(row, items[start:start + cols]):
            with col:
                st.markdown(
                    f'<div class="kpi"><div class="label">{item["label"]}</div>'
                    f'<div class="value">{item["value"]}</div>'
                    f'<div class="hint">{item.get("hint", "")}</div></div>',
                    unsafe_allow_html=True,
                )


def note(text: str) -> None:
    st.markdown(f'<div class="note">{text}</div>', unsafe_allow_html=True)


def guard(df: pd.DataFrame, message: str = "暂无数据，请先运行 ETL 与 ADS 构建脚本") -> bool:
    if df is None or len(df) == 0:
        st.warning(message)
        return False
    return True


def style_fig(fig: go.Figure, height: int = 380, title: str | None = None) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=40 if title else 20, b=10),
        title=title,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#fff",
        font=dict(family="Microsoft YaHei, Segoe UI, sans-serif", size=12, color="#1F2937"),
        colorway=COLOR_SEQ,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        hovermode="x unified",
    )
    fig.update_xaxes(showgrid=False, linecolor="#E5E7EB")
    fig.update_yaxes(gridcolor="#EEF2F7", zeroline=False)
    return fig


PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}
