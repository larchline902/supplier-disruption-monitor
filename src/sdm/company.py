"""Typed loader for the company data in data/company/*.csv."""
import csv
from functools import cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, field_validator, model_validator

from sdm.paths import COMPANY_DIR

LIST_SEP = "; "


class Row(BaseModel):
    """Base for one CSV row: empty strings become None."""

    @model_validator(mode="before")
    @classmethod
    def empty_to_none(cls, data: Any) -> Any:
        if isinstance(data, dict):
            return {k: (None if v == "" else v) for k, v in data.items()}
        return data


def split_list(value: Any) -> Any:
    if value is None:
        return []
    if isinstance(value, str):
        return [item.strip() for item in value.split(LIST_SEP) if item.strip()]
    return value


class Supplier(Row):
    supplier_id: str
    name: str
    aliases: list[str]
    country_hq: str
    type: str
    listed: bool
    role: str

    _split = field_validator("aliases", mode="before")(split_list)

    @property
    def names(self) -> list[str]:
        return [self.name, *self.aliases]


class Site(Row):
    site_id: str
    supplier_id: str
    site_name: str
    city: str
    region: str
    country: str
    makes_for_us: str
    verified: Literal["yes", "no", "partial"]
    note: str | None = None
    source_url: str | None = None


class Part(Row):
    part_id: str
    name: str
    commodity: str
    kind: Literal["component", "subassembly"]
    primary_supplier_id: str
    primary_site_id: str
    alt_supplier_id: str | None = None
    alt_site_id: str | None = None
    alt_qualification_weeks: int | None = None
    sole_source: bool
    unit_cost_chf: float
    lead_time_weeks: int
    inventory_days: int
    inbound_lane_id: str


class BomLine(Row):
    parent_id: str
    child_id: str
    qty_per_parent: float


class Product(Row):
    product_id: str
    name: str
    description: str
    plant: str
    annual_units: int
    unit_price_chf: float
    annual_revenue_chf: float
    gross_margin_pct: float
    finished_goods_days: int


class Lane(Row):
    lane_id: str
    name: str
    mode: str
    origin: str
    destination: str
    route: list[str]
    carriers: list[str]
    transit_days: int
    transit_days_via_cape: int | None = None

    _split = field_validator("route", "carriers", mode="before")(split_list)

    @property
    def cape_extra_days(self) -> int | None:
        """Extra transit days when ships go round the Cape; None if the lane has no Cape route."""
        if self.transit_days_via_cape is None:
            return None
        return self.transit_days_via_cape - self.transit_days


class Company(BaseModel):
    suppliers: dict[str, Supplier]
    sites: dict[str, Site]
    parts: dict[str, Part]
    bom: list[BomLine]
    products: dict[str, Product]
    lanes: dict[str, Lane]

    def sites_of(self, supplier_id: str) -> list[Site]:
        return [s for s in self.sites.values() if s.supplier_id == supplier_id]

    def parts_from(self, supplier_id: str) -> list[Part]:
        """Parts where the supplier is the primary or the alternative source."""
        return [
            p for p in self.parts.values()
            if supplier_id in (p.primary_supplier_id, p.alt_supplier_id)
        ]


def _read(directory: Path, name: str) -> list[dict[str, str]]:
    with open(directory / f"{name}.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_company(directory: Path = COMPANY_DIR) -> Company:
    """Read the company CSV files into a Company with lookups by ID."""
    return Company(
        suppliers={r["supplier_id"]: Supplier(**r) for r in _read(directory, "suppliers")},
        sites={r["site_id"]: Site(**r) for r in _read(directory, "supplier_sites")},
        parts={r["part_id"]: Part(**r) for r in _read(directory, "parts")},
        bom=[BomLine(**r) for r in _read(directory, "bom")],
        products={r["product_id"]: Product(**r) for r in _read(directory, "products")},
        lanes={r["lane_id"]: Lane(**r) for r in _read(directory, "lanes")},
    )


@cache
def default_company() -> Company:
    """The company from data/company/, loaded once per process."""
    return load_company()
