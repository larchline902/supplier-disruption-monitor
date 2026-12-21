"""Tests for the agent tools: short text out, never an exception on bad input."""
import logging

import pytest

from sdm.tools import find_sites, find_supplier, get_exposure, list_lanes


def test_find_supplier_matched_lists_sites_and_parts():
    text = find_supplier("Renesas")
    assert text.startswith("Matched.")
    assert "S01 Renesas Electronics" in text
    assert "site SS01 Naka Factory" in text
    assert "part PT01" in text


def test_find_supplier_shows_alternative_role():
    text = find_supplier("STMicroelectronics")
    assert "part PT02 Battery management MCU (alternative source)" in text
    assert "part PT17 Servo power device (primary source)" in text


def test_find_supplier_carrier_shows_lanes():
    assert "carrier on lane L1" in find_supplier("Maersk")


def test_find_supplier_ambiguous_does_not_pick():
    text = find_supplier("Samsung")
    assert text.startswith("Ambiguous:")
    assert "S10 Samsung SDI" in text


@pytest.mark.parametrize("name", ["Renault", "Infinera", "Samsung Electronics", "LG Electronics", "JL Audio"])
def test_find_supplier_not_found_lists_valid_options(name):
    text = find_supplier(name)
    assert text.startswith("Not found:")
    assert "Known suppliers: S01 Renesas Electronics" in text
    assert "S23 Kuehne+Nagel" in text


@pytest.mark.parametrize("bad", ["", "   ", None, 42])
def test_find_supplier_bad_argument(bad):
    text = find_supplier(bad)
    assert text.startswith("Error:")
    assert "Known suppliers" in text


def test_find_sites():
    text = find_sites("Austin, Texas")
    assert text.startswith("Matched:")
    assert "site SS02" in text and "site SS03" in text
    assert "supplier S03 Infineon Technologies" in text


def test_find_sites_ambiguous_country():
    assert find_sites("Japan").startswith("Ambiguous:")


@pytest.mark.parametrize("bad", ["Paris", "", None])
def test_find_sites_bad_argument(bad):
    text = find_sites(bad)
    assert text.startswith(("Not found:", "Error:"))
    if bad == "Paris":
        assert "Hitachinaka (Ibaraki, JP)" in text


def test_list_lanes():
    text = list_lanes()
    assert text.count("\n") == 4
    assert "L1 China to Rotterdam (sea)" in text
    assert "12 extra days via the Cape" in text


def test_get_exposure_report():
    text = get_exposure(site_ids=["SS01"], outage_days=90)
    assert "PT01" in text
    assert "P1 TD-M90 mid-drive motor: gap 15 days" in text
    assert "Total revenue at risk CHF 6,246,575" in text


def test_get_exposure_accepts_single_id_as_string():
    assert "Total revenue at risk CHF 6,246,575" in get_exposure(site_ids="SS01", outage_days=90)


@pytest.mark.parametrize("kwargs, expected", [
    ({"supplier_ids": ["S99"], "outage_days": 10}, "Unknown supplier IDs: S99. Valid: S01"),
    ({"site_ids": ["SS99"], "outage_days": 10}, "Unknown site IDs: SS99. Valid: SS01"),
    ({"lane_ids": ["L6"]}, "Unknown lane IDs: L6. Valid: L1, L2, L3, L4, L5"),
    ({"site_ids": ["SS01"]}, "outage_days is required"),
    ({"lane_ids": ["L4"]}, "no Cape route"),
    ({"site_ids": ["SS01"], "outage_days": -5}, "0 or more"),
    ({"site_ids": ["SS01"], "outage_days": "ninety"}, "Error:"),
    ({}, "give at least one supplier, site or lane ID"),
])
def test_get_exposure_bad_arguments_return_text(kwargs, expected):
    text = get_exposure(**kwargs)
    assert text.startswith("Error:")
    assert expected in text


def test_get_exposure_no_parts_affected():
    assert get_exposure(supplier_ids=["S21"], outage_days=10) == "No parts are affected by these IDs."


def test_tool_calls_are_logged(caplog):
    with caplog.at_level(logging.INFO, logger="sdm.tools"):
        find_supplier("Renesas")
    assert "tool find_supplier" in caplog.text
    assert "Renesas" in caplog.text
