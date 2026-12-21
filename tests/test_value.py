"""Tests for the value calculation (plan 6b), without runs or models."""
from datetime import date

from eval.value import ANALYST_MINUTES, MANUAL_LAG_DAYS, days_gained, gap_exposure, value_row

MARGINS = {"P1": 0.34, "P2": 0.28}


def alert(total, products):
    return {"exposure": {"report": {"total_revenue_at_risk_chf": total, "products": products}}}


def product(pid, revenue, gap):
    return {"product_id": pid, "annual_revenue_chf": revenue, "gap_days": gap}


def test_days_gained_counts_the_manual_lag_and_never_goes_negative():
    impact = date(2025, 6, 4)
    assert days_gained(date(2025, 4, 4), impact) == 61 + MANUAL_LAG_DAYS
    assert days_gained(impact, impact) == MANUAL_LAG_DAYS
    assert days_gained(date(2025, 7, 1), impact) == 0
    assert days_gained(None, impact) == 0


def test_gap_exposure_uses_the_worst_alert_and_only_products_short():
    alerts = [alert(0, [product("P1", 365e5, 0)]),
              alert(5e6, [product("P1", 365e5, 30), product("P2", 365e4, 0)]),
              {"exposure": None}]
    exp = gap_exposure(alerts, MARGINS)
    assert exp["products_short"] == ["P1"] and exp["gap_days"] == 30
    assert round(exp["revenue_per_day_chf"]) == 100_000 and round(exp["margin_per_day_chf"]) == 34_000
    assert gap_exposure([], MARGINS)["revenue_per_day_chf"] == 0


def test_value_caps_each_product_at_its_own_gap():
    alerts = [alert(1, [product("P1", 365e5, 45), product("P2", 365e5, 5)])]
    row = value_row("D5", date(2025, 4, 4), date(2025, 6, 4), alerts, api_usd=0, margins=MARGINS)
    # 64.5 days gained: P1 saves its 45 days, P2 only its 5, never more than the revenue at risk.
    assert row["value_revenue_chf"] == 45 * 100_000 + 5 * 100_000


def test_value_is_capped_by_the_gap_and_cost_counts_analyst_minutes():
    alerts = [alert(5e6, [product("P1", 365e5, 10)])] * 3
    row = value_row("D5", date(2025, 4, 4), date(2025, 6, 4), alerts, api_usd=1.0, margins=MARGINS)
    assert row["warning_days"] == 61 and row["value_revenue_chf"] == 10 * 100_000
    assert row["analyst_chf"] == 3 * ANALYST_MINUTES / 60 * 90
    cover_holds = value_row("D4", date(2023, 12, 16), date(2023, 12, 15), [alert(0, [product("P1", 1e6, 0)])], 0.1, MARGINS)
    assert cover_holds["warning_days"] == -1 and cover_holds["value_revenue_chf"] == 0
