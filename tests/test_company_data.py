"""Integrity checks on the draft company data in data/company/."""
import csv

import pytest

from sdm.paths import COMPANY_DIR


def read(name: str) -> list[dict]:
    with open(COMPANY_DIR / name, newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def data() -> dict[str, list[dict]]:
    names = ["suppliers", "supplier_sites", "parts", "products", "bom", "lanes"]
    return {n: read(f"{n}.csv") for n in names}


def ids(rows: list[dict], key: str) -> set[str]:
    values = [r[key] for r in rows]
    assert len(values) == len(set(values)), f"duplicate {key}"
    return set(values)


def test_references_resolve(data):
    suppliers = ids(data["suppliers"], "supplier_id")
    sites = {r["site_id"]: r for r in data["supplier_sites"]}
    lanes = ids(data["lanes"], "lane_id")
    for site in sites.values():
        assert site["supplier_id"] in suppliers
    for part in data["parts"]:
        assert part["primary_supplier_id"] in suppliers
        assert sites[part["primary_site_id"]]["supplier_id"] == part["primary_supplier_id"]
        assert part["inbound_lane_id"] in lanes
        if part["alt_supplier_id"]:
            assert sites[part["alt_site_id"]]["supplier_id"] == part["alt_supplier_id"]


def test_sole_source_flag_matches_alternative(data):
    for part in data["parts"]:
        assert (part["sole_source"] == "yes") == (part["alt_supplier_id"] == ""), part["part_id"]


def test_bom_references_and_coverage(data):
    products = ids(data["products"], "product_id")
    parts = ids(data["parts"], "part_id")
    children = {r["child_id"] for r in data["bom"]}
    for row in data["bom"]:
        assert row["parent_id"] in products | parts
        assert row["child_id"] in parts
        assert float(row["qty_per_parent"]) > 0
    assert parts == children, "every part should appear in the BOM"


def test_revenue_is_units_times_price(data):
    for p in data["products"]:
        assert int(p["annual_units"]) * int(p["unit_price_chf"]) == int(p["annual_revenue_chf"])
