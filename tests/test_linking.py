"""Tests for name and place linking, including the look-alikes in docs/data.md."""
import pytest

from sdm.linking import LinkStatus, link_place, link_supplier, site_name_phrases

MATCHED, AMBIGUOUS, NOT_FOUND = LinkStatus.MATCHED, LinkStatus.AMBIGUOUS, LinkStatus.NOT_FOUND


@pytest.mark.parametrize("name, supplier_id", [
    ("Renesas", "S01"),
    ("renesas electronics corp", "S01"),
    ("RENESAS", "S01"),
    ("Infineon Technologies AG", "S03"),
    ("NXP Austin", "S02"),
    ("Samsung SDI", "S10"),
    ("LG Energy Solution", "S11"),
    ("JL Mag", "S06"),
    ("Ningbo Yunsheng", "S05"),
    ("Hapag Lloyd", "S22"),
    ("Kuehne + Nagel", "S23"),
    ("ST", "S04"),
    ("6723.T", "S01"),
    ("Fire at the Renesas Naka plant", "S01"),
])
def test_supplier_matched(company, name, supplier_id):
    link = link_supplier(company, name)
    assert link.status is MATCHED, link.reason
    assert link.supplier_ids == [supplier_id]


@pytest.mark.parametrize("name", [
    "Renault", "Infinera", "Samsung Electronics", "LG Electronics", "JL Audio",
    "Toyota", "Renesasx", "St. Louis plant", "",
])
def test_look_alikes_not_found(company, name):
    link = link_supplier(company, name)
    assert link.status is NOT_FOUND, link.reason
    assert link.supplier_ids == []


@pytest.mark.parametrize("name, candidate", [("Samsung", "S10"), ("LG", "S11"), ("samsung", "S10")])
def test_bare_group_names_are_ambiguous(company, name, candidate):
    link = link_supplier(company, name)
    assert link.status is AMBIGUOUS
    assert link.supplier_ids == [candidate]
    assert "only part of a supplier name" in link.reason


def test_ningbo_alone_is_a_place_not_the_supplier(company):
    link = link_supplier(company, "Ningbo")
    assert link.status is NOT_FOUND
    assert "is a place" in link.reason


def test_several_suppliers_named_is_ambiguous(company):
    link = link_supplier(company, "Maersk and Hapag-Lloyd")
    assert link.status is AMBIGUOUS
    assert link.supplier_ids == ["S21", "S22"]


def test_single_letter_is_not_a_partial_match(company):
    assert link_supplier(company, "a").status is NOT_FOUND


@pytest.mark.parametrize("place, site_ids, level", [
    ("Austin, Texas", ["SS02", "SS03"], "city"),
    ("Hitachinaka", ["SS01"], "city"),
    ("Ningbo port", ["SS07"], "city"),
    ("Bavaria", ["SS14", "SS17", "SS22"], "region"),
    ("Isère", ["SS06"], "region"),
    ("north rhine-westphalia", ["SS16", "SS19"], "region"),
    ("Lithuania", ["SS15"], "country"),
    ("IT", ["SS05"], "country"),
])
def test_place_matched(company, place, site_ids, level):
    link = link_place(company, place)
    assert link.status is MATCHED, link.reason
    assert link.site_ids == site_ids
    assert link.level == level


@pytest.mark.parametrize("place, site_ids", [
    ("Japan", ["SS01", "SS10"]),
    ("JP", ["SS01", "SS10"]),
    ("United States", ["SS02", "SS03"]),
    ("China", ["SS07", "SS08", "SS09", "SS13"]),
])
def test_country_with_several_sites_is_ambiguous(company, place, site_ids):
    link = link_place(company, place)
    assert link.status is AMBIGUOUS
    assert link.site_ids == site_ids
    assert link.level == "country"


@pytest.mark.parametrize("place", ["Paris", "it", "my", "Austinville", "Rotterdam", ""])
def test_place_not_found(company, place):
    # Lower-case "it" and "my" are words, not the codes for Italy and Malaysia.
    link = link_place(company, place)
    assert link.status is NOT_FOUND
    assert link.site_ids == []


@pytest.mark.parametrize("name", ["Tokyo Electron (TEL)", "TEL", "Tokyo Electron"])
def test_tokyo_electron_is_not_te_connectivity(company, name):
    # "TEL" was an alias of TE Connectivity (S19) but is also Tokyo Electron's ticker.
    link = link_supplier(company, name)
    assert link.status is NOT_FOUND, link.reason
    assert "TEL" not in company.suppliers["S19"].aliases


@pytest.mark.parametrize("place, site_id", [
    ("Naka", "SS01"),
    ("Naka factory", "SS01"),
    ("Renesas Naka fab", "SS01"),
    ("Takefu", "SS10"),
    ("Takefu plant", "SS10"),
    ("Oak Hill", "SS02"),
    ("ATMC", "SS02"),
    ("Eckenhagen", "SS16"),
])
def test_place_matches_site_name(company, place, site_id):
    link = link_place(company, place)
    assert link.status is MATCHED, link.reason
    assert link.site_ids == [site_id]
    assert link.level == "site"


@pytest.mark.parametrize("place", ["plant", "factory", "the fab", "Austin fabs"])
def test_generic_site_words_alone_do_not_match_a_site(company, place):
    link = link_place(company, place)
    assert link.level != "site"


def test_site_name_phrases(company):
    assert site_name_phrases(company.sites["SS01"]) == ["Naka"]
    assert site_name_phrases(company.sites["SS02"]) == ["Oak Hill", "ATMC"]
    # "Ningbo plant" only repeats the city, so the city rule handles it.
    assert site_name_phrases(company.sites["SS07"]) == []
