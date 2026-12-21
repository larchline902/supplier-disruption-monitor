"""Tests for exposure rules v0, including the four worked examples in docs/data.md."""
import pytest

from sdm.company import BomLine
from sdm.exposure import compute_exposure


def summary(report):
    return {p.product_id: (p.gap_days, round(p.revenue_at_risk_chf)) for p in report.products}


def test_renesas_naka_fire(company):
    report = compute_exposure(company, site_ids=["SS01"], outage_days=90)
    assert summary(report) == {"P1": (15, 3_945_205), "P2": (10, 821_918), "P5": (15, 1_479_452)}
    assert round(report.total_revenue_at_risk_chf) == 6_246_575
    assert [ap.part_id for ap in report.affected_parts] == ["PT01"]
    p1 = next(p for p in report.products if p.product_id == "P1")
    assert p1.cover_days == 75  # 45 (PT01) + 10 (PT10) + 20 (P1 finished goods)


def test_chinese_magnet_makers(company):
    report = compute_exposure(company, supplier_ids=["S05", "S06", "S07"], outage_days=120)
    assert summary(report) == {"P1": (0, 0), "P2": (45, 3_698_630), "P5": (37, 3_649_315)}
    assert round(report.total_revenue_at_risk_chf) == 7_347_945
    parts = {ap.part_id: ap for ap in report.affected_parts}
    assert parts["PT05"].effective_outage_days == 70
    assert parts["PT05"].capped_by_alternative == "S09"
    assert parts["PT06"].effective_outage_days == 120
    assert parts["PT07"].effective_outage_days == 112


def test_austin_fabs(company):
    report = compute_exposure(company, site_ids=["SS02", "SS03"], outage_days=120)
    assert summary(report) == {"P3": (24, 4_208_219), "P4": (35, 1_342_466)}
    assert round(report.total_revenue_at_risk_chf) == 5_550_685
    assert report.revenue_exposed_chf == 78_000_000


def test_suez_lanes_default_outage(company):
    report = compute_exposure(company, lane_ids=["L1", "L2"])
    assert summary(report) == {"P1": (0, 0), "P2": (0, 0), "P3": (0, 0), "P5": (0, 0)}
    assert report.total_revenue_at_risk_chf == 0
    assert report.revenue_exposed_chf == 226_000_000
    assert {ap.effective_outage_days for ap in report.affected_parts} == {12}


def test_revenue_exposed_counts_products_with_zero_gap(company):
    report = compute_exposure(company, site_ids=["SS01"], outage_days=90)
    assert report.revenue_exposed_chf == 162_000_000
    short = compute_exposure(company, site_ids=["SS01"], outage_days=10)
    assert short.total_revenue_at_risk_chf == 0
    assert short.revenue_exposed_chf == 162_000_000


def test_alternative_does_not_help_against_lane_hit(company):
    report = compute_exposure(company, lane_ids=["L1"], outage_days=120)
    pt05 = next(ap for ap in report.affected_parts if ap.part_id == "PT05")
    assert pt05.effective_outage_days == 120
    assert pt05.capped_by_alternative is None


def test_alternative_hit_too_gives_no_cap(company):
    # PT05's alternative is Vacuumschmelze (S09); with S09 also hit there is no cap.
    report = compute_exposure(company, supplier_ids=["S05", "S09"], outage_days=120)
    pt05 = next(ap for ap in report.affected_parts if ap.part_id == "PT05")
    assert pt05.effective_outage_days == 120
    p1 = next(p for p in report.products if p.product_id == "P1")
    assert p1.gap_days == 40  # 120 - (60 + 20)


def test_alternative_site_hit_gives_no_cap(company):
    report = compute_exposure(company, site_ids=["SS02", "SS06"], outage_days=120)
    pt02 = next(ap for ap in report.affected_parts if ap.part_id == "PT02")
    assert pt02.effective_outage_days == 120


def test_supplier_hit_covers_all_its_sites(company):
    report = compute_exposure(company, supplier_ids=["S03"], outage_days=30)
    assert {ap.part_id for ap in report.affected_parts} == {"PT03", "PT04"}


def test_gaps_take_the_max_not_the_sum(company):
    # Zollner (S12) makes PT10, which also carries PT01 into P1.
    report = compute_exposure(company, supplier_ids=["S01", "S12"], outage_days=100)
    p1 = next(p for p in report.products if p.product_id == "P1")
    # PT10 cover 10 + 20 = 30 -> 70; PT01 cover 75 -> 25. Max is 70.
    assert p1.gap_days == 70
    assert p1.driving_part_id == "PT10"


def test_smallest_cover_over_several_paths(company):
    # Add a direct path P1 -> PT01 next to P1 -> PT10 -> PT01: cover 45 + 20 = 65 beats 75.
    extra = BomLine(parent_id="P1", child_id="PT01", qty_per_parent=1)
    changed = company.model_copy(update={"bom": [*company.bom, extra]})
    report = compute_exposure(changed, site_ids=["SS01"], outage_days=90)
    p1 = next(p for p in report.products if p.product_id == "P1")
    assert (p1.gap_days, p1.cover_days) == (25, 65)


def test_cover_uses_each_products_finished_goods(company):
    # PT16 connectors go straight into every product; P4 has the most finished goods (30).
    report = compute_exposure(company, site_ids=["SS21"], outage_days=80)
    gaps = {p.product_id: p.gap_days for p in report.products}
    assert gaps == {"P1": 15, "P2": 10, "P3": 20, "P4": 5, "P5": 15}


def test_nothing_hit(company):
    report = compute_exposure(company, outage_days=30)
    assert report.affected_parts == [] and report.products == []
    assert report.total_revenue_at_risk_chf == 0


@pytest.mark.parametrize("kwargs, message", [
    ({"supplier_ids": ["S99"], "outage_days": 10}, "Unknown supplier IDs: S99"),
    ({"site_ids": ["SS1"], "outage_days": 10}, "Unknown site IDs: SS1"),
    ({"lane_ids": ["L9"]}, "Unknown lane IDs: L9"),
    ({"site_ids": ["SS01"]}, "outage_days is required"),
    ({"lane_ids": ["L3"]}, "no Cape route"),
    ({"site_ids": ["SS01"], "outage_days": -1}, "0 or more"),
])
def test_bad_input_raises_value_error(company, kwargs, message):
    with pytest.raises(ValueError, match=message):
        compute_exposure(company, **kwargs)
