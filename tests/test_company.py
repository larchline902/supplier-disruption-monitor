"""Tests for the typed company loader."""
import shutil

import pytest
from pydantic import ValidationError

from sdm.company import load_company
from sdm.paths import COMPANY_DIR


def test_counts(company):
    assert len(company.suppliers) == 23
    assert len(company.sites) == 22
    assert len(company.parts) == 19
    assert len(company.products) == 5
    assert len(company.lanes) == 5
    assert len(company.bom) == 30


def test_aliases_split_on_semicolon(company):
    assert company.suppliers["S01"].aliases == ["Renesas", "Renesas Electronics Corp", "6723.T"]
    assert company.suppliers["S01"].names[0] == "Renesas Electronics"


def test_empty_strings_become_none(company):
    pt01 = company.parts["PT01"]
    assert pt01.alt_supplier_id is None
    assert pt01.alt_site_id is None
    assert pt01.alt_qualification_weeks is None
    assert company.sites["SS01"].note is None
    assert company.sites["SS01"].source_url is None
    assert company.lanes["L3"].transit_days_via_cape is None


def test_types(company):
    pt05 = company.parts["PT05"]
    assert pt05.sole_source is False
    assert pt05.alt_qualification_weeks == 10
    assert pt05.inventory_days == 60
    assert company.parts["PT01"].sole_source is True
    assert company.suppliers["S09"].listed is False
    assert company.products["P1"].annual_revenue_chf == 96_000_000
    assert company.sites["SS10"].verified == "partial"


def test_lane_lists_and_cape_days(company):
    l1 = company.lanes["L1"]
    assert l1.carriers == ["S21", "S22"]
    assert l1.route == ["Strait of Malacca", "Red Sea", "Suez Canal"]
    assert l1.cape_extra_days == 12
    assert company.lanes["L3"].cape_extra_days is None


def test_lookup_helpers(company):
    assert [s.site_id for s in company.sites_of("S03")] == ["SS03", "SS04"]
    assert {p.part_id for p in company.parts_from("S04")} == {"PT02", "PT03", "PT17"}
    assert company.sites_of("S99") == []


def test_bad_value_fails_loudly(tmp_path):
    for f in COMPANY_DIR.glob("*.csv"):
        shutil.copy(f, tmp_path / f.name)
    path = tmp_path / "parts.csv"
    path.write_text(path.read_text().replace(",yes,6.50,", ",maybe,6.50,"))
    with pytest.raises(ValidationError):
        load_company(tmp_path)
