"""看板与指标服务测试：服务表非空、分析函数可查询、组件格式函数正确。"""
from __future__ import annotations

import pytest

from analytics import overview, revenue, spatial, temporal
from dashboard.components import fmt_float, fmt_int, fmt_money


pytestmark = pytest.mark.integration


def test_kpi_available():
    kpi = overview.kpi()
    if not kpi:
        pytest.skip("ADS 服务表未构建")
    assert kpi["total_trips"] > 0
    assert kpi["total_revenue"] > 0
    assert 0 <= kpi["avg_speed"] < 100


def test_daily_trend_filter():
    df = overview.daily_trend()
    if df.empty:
        pytest.skip("ADS 服务表未构建")
    dates = overview.date_bounds()
    filtered = overview.daily_trend(dates[0], dates[1])
    assert len(filtered) <= len(df)
    assert filtered["trip_count"].sum() > 0
    sub = overview.daily_trend(dates[0], dates[0])
    assert len(sub) == 1


def test_monthly_trend_has_mom():
    df = overview.monthly_trend()
    if df.empty:
        pytest.skip("ADS 服务表未构建")
    assert "trip_mom_pct" in df.columns
    assert len(df) >= 3


def test_hourly_demand_covers_24h():
    df = temporal.hourly_demand()
    if df.empty:
        pytest.skip("ADS 服务表未构建")
    for day_type in ("工作日", "周末"):
        hours = set(df[df["day_type"] == day_type]["trip_hour"])
        assert hours == set(range(24))


def test_zone_ranking_top_n_and_borough():
    df = spatial.zone_ranking(5)
    if df.empty:
        pytest.skip("ADS 服务表未构建")
    assert len(df) == 5
    assert df["demand_rank"].min() == 1
    all_boroughs = spatial.borough_list()
    assert "全部" in all_boroughs
    assert len(spatial.zone_ranking(5, "Manhattan")) <= 5


def test_borough_flow_matrix_square():
    m = spatial.borough_flow_matrix()
    if m.empty:
        pytest.skip("ADS 服务表未构建")
    assert m.shape[0] == m.shape[1]


def test_distance_distribution_sorted():
    df = revenue.distance_distribution()
    if df.empty:
        pytest.skip("ADS 服务表未构建")
    assert df.iloc[0]["distance_bucket"] == "0-1 mi"
    assert df["share_pct"].sum() > 90


def test_formatters():
    assert fmt_int(1234567) == "1,234,567"
    assert fmt_float(12.3456, 2, "%") == "12.35%"
    assert fmt_int(None) == "—"
    assert fmt_float("bad") == "—"
    assert fmt_money(252294028.17) == "$252.3M"
    assert fmt_money(27.47) == "$27"
