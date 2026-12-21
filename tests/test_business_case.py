"""The business case arithmetic (eval/business_case.py): costs, break-even and cumulative cash."""
import json
from pathlib import Path

import pytest

from eval import business_case as bc
from sdm.company import default_company

VALUE = json.loads((Path(bc.HERE) / "results" / "value.json").read_text(encoding="utf-8"))


def test_total_cost_is_one_off_plus_running_years():
    assert bc.total_cost(0) == sum(bc.ONE_OFF.values())
    assert bc.total_cost(3) == sum(bc.ONE_OFF.values()) + 3 * sum(bc.RUN_PER_YEAR.values())


def test_break_even_days_divides_cost_by_margin_per_day():
    assert bc.break_even_days(bc.total_cost(), years=bc.HORIZON_YEARS) == pytest.approx(1.0)
    with pytest.raises(ValueError):
        bc.break_even_days(0)


def test_cumulative_cash_without_an_event_never_pays_back():
    cash = bc.cumulative_cash(0.0)
    assert cash[0] == -sum(bc.ONE_OFF.values())
    assert len(cash) == bc.HORIZON_YEARS + 1
    assert all(later < earlier for earlier, later in zip(cash, cash[1:]))
    assert bc.payback_year(cash) is None


def test_an_event_is_booked_once_in_its_year():
    quiet, hit = bc.cumulative_cash(0.0), bc.cumulative_cash(300_000.0, event_year=2)
    assert hit[1] == quiet[1]
    assert hit[2] - quiet[2] == pytest.approx(300_000.0)
    assert hit[3] - quiet[3] == pytest.approx(300_000.0)
    assert bc.payback_year(hit) == 2


def test_build_uses_the_measured_value_of_the_renesas_fire():
    case = bc.build(VALUE)
    d1 = next(r for r in VALUE["alerts"] if r["disruption_id"] == "D1")
    assert case["event_value_upper_chf"] == d1["value_margin_chf"]
    assert case["event_value_base_chf"] == pytest.approx(bc.REALISED_SHARE * d1["value_margin_chf"])
    assert case["break_even_days"] < case["days_gained_measured"]
    assert "Break-even" in bc.render(case)


def test_every_cost_is_a_sum_of_quantities_times_rates():
    for name, parts in bc.ONE_OFF_PARTS.items():
        assert bc.ONE_OFF[name] == sum(value for _, value in parts)
        assert all(text and value > 0 for text, value in parts)
    assert bc.ONE_OFF["MVP build (this project)"] == 30 * bc.DAY_INTERNAL
    assert sum(bc.RUN_PER_YEAR.values()) == sum(value for _, value in bc.RUN_PARTS.values())
    assert bc.RUN_PER_YEAR["Review of warnings"] == pytest.approx(1500.0)


def test_max_cash_out_is_the_lowest_point():
    assert bc.max_cash_out([-105.0, -121.0, 126.0, 110.0]) == -121.0
    quiet = bc.cumulative_cash(0.0)
    assert bc.max_cash_out(quiet) == quiet[-1]


def test_break_even_interval_is_where_the_expected_cash_is_zero():
    value = 250_000.0
    every = bc.break_even_interval_years(value)
    assert bc.expected_net(value, every) == pytest.approx(0.0, abs=1e-6)
    assert bc.break_even_interval_years(2 * value) == pytest.approx(2 * every)   # a bigger event may be rarer
    assert bc.expected_net(value, every / 2) > 0 > bc.expected_net(value, every * 2)
    with pytest.raises(ValueError):
        bc.expected_net(value, 0)


def test_build_reports_frequency_low_point_and_stakeholders():
    case = bc.build(VALUE)
    assert case["events_outlasting_stock"] == 1 and case["replay_years"] == 5
    assert case["observed_interval_years"] == 5.0
    assert case["break_even_interval_years"]["upper"] == pytest.approx(2 * case["break_even_interval_years"]["base"])
    assert case["max_cash_out_chf"]["no_event"] == case["cumulative_cash_chf"]["no_event"][-1]
    assert case["max_cash_out_chf"]["one_event_base"] == case["cumulative_cash_chf"]["one_event_base"][1]
    assert case["stakeholders"][0][0] == "Sponsor"
    text = bc.render(case)
    for heading in ("## Route 1: keep the days as protection", "## Route 2: bank the days as less buffer stock",
                    "## What else Talgrat could do", "## What changes the answer", "## Who is involved",
                    "How we get there", "Lowest point", "Wall Street Journal"):
        assert heading in text


def test_annual_usage_walks_both_levels_of_the_bill_of_materials():
    company = default_company()
    usage = bc.annual_usage(company)
    p1, p2, p5 = (company.products[p].annual_units for p in ("P1", "P2", "P5"))
    assert usage["PT10"] == p1 + p2                      # one controller board in each of the two motors
    assert usage["PT01"] == p1 + p2 + p5                 # the chip sits on the motor boards and on the servo board
    assert usage["PT03"] == 6 * (p1 + p2)
    by_hand = sum(units * company.parts[part].unit_cost_chf for part, units in usage.items()) / 365
    assert bc.stock_value_per_day(company) == pytest.approx(by_hand)
    assert 150_000 < by_hand < 200_000


def test_stock_route_breaks_even_where_the_saving_covers_the_quiet_cost():
    carry = 35_000.0
    days = bc.break_even_stock_days(carry)
    assert bc.cumulative_cash(0.0, saving_per_year=days * carry)[-1] == pytest.approx(0.0, abs=1e-6)
    assert bc.cumulative_cash(0.0, saving_per_year=2 * days * carry)[-1] > 0
    with pytest.raises(ValueError):
        bc.break_even_stock_days(0)


def test_chance_of_event_compounds_over_the_years():
    assert bc.chance_of_event(0.2, 1) == pytest.approx(0.2)
    assert bc.chance_of_event(0.2, 3) == pytest.approx(1 - 0.8 ** 3)
    assert bc.chance_of_event(0.0, 5) == 0.0


def test_net_after_agrees_with_the_cash_lines():
    case = bc.build(VALUE)
    margin, carry = case["margin_per_day_chf"], case["carry_per_stock_day_chf"]
    cash = case["cumulative_cash_chf"]
    assert bc.net_after(margin) == pytest.approx(cash["no_event"][-1])
    assert bc.net_after(margin, events=1, days_gained=case["days_gained_measured"]) == pytest.approx(cash["one_event_base"][-1])
    assert bc.net_after(margin, stock_days=bc.STOCK_DAYS_BANKED, carry_per_day_year=carry) == pytest.approx(cash["stock_route"][-1])
    assert bc.net_after(margin, events=1, days_gained=case["days_gained_measured"], stock_days=bc.STOCK_DAYS_BANKED,
                        carry_per_day_year=carry) == pytest.approx(cash["stock_route_one_event"][-1])


def test_the_two_routes_and_their_honest_limits():
    case = bc.build(VALUE)
    lo, hi = case["days_gained_range"]
    assert (lo, hi) == (2.5, 4.5)
    assert bc.STOCK_DAYS_BANKED < lo                                     # never bank more than the smallest gain
    assert case["break_even_stock_days"] < bc.STOCK_DAYS_BANKED
    assert case["cumulative_cash_chf"]["stock_route"][-1] > 0            # pays with no event at all
    assert case["payback_year"]["stock_route"] is not None
    worse = {row["assumption"]: row["cases"][0][1] for row in case["sensitivity"]}
    assert worse["Share of the days turned into parts"] < 0             # the table shows where it fails
    assert worse["Carrying cost of stock a year"] < 0
    assert len(case["alternatives"]) == 4 and case["alternatives"][-1][0] == "The monitor"
