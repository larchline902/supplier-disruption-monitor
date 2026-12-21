"""Exposure rules v0 from docs/data.md. All exposure logic lives in this one module.

1. A part is affected if its primary site, its primary supplier or its inbound lane is hit.
2. Effective outage: the outage days, capped at alt_qualification_weeks * 7 when the part was
   hit through its supplier or site and has an alternative source that is not hit itself.
   Alternatives do not help against lane hits.
3. Cover along a path from part to product: the part's inventory_days, plus inventory_days of
   every subassembly on the path, plus the product's finished_goods_days. Smallest over paths.
4. Gap days per product: largest max(0, effective outage - cover) over its affected parts.
5. Revenue at risk per product: annual_revenue_chf / 365 * gap days. Total is the sum.
6. Revenue exposed: full annual revenue of every product containing an affected part.

Without outage_days, a lane hit uses the lane's extra transit days via the Cape.
"""
from collections.abc import Iterable, Iterator

from pydantic import BaseModel, Field

from sdm.company import Company, Part


class AffectedPart(BaseModel):
    part_id: str
    name: str
    hit_via: list[str] = Field(description="What hit the part, e.g. 'site SS01' or 'lane L1'.")
    outage_days: int
    effective_outage_days: int
    capped_by_alternative: str | None = Field(
        default=None, description="Alternative supplier ID that caps the outage, if any.")


class ProductExposure(BaseModel):
    product_id: str
    name: str
    annual_revenue_chf: float
    gap_days: int
    driving_part_id: str = Field(description="Affected part with the largest outage beyond cover.")
    cover_days: int = Field(description="Cover of the driving part on its shortest path.")
    revenue_at_risk_chf: float


class ExposureReport(BaseModel):
    supplier_ids: list[str]
    site_ids: list[str]
    lane_ids: list[str]
    outage_days: int | None = Field(description="Outage given by the caller; None means lane defaults.")
    affected_parts: list[AffectedPart]
    products: list[ProductExposure]
    total_revenue_at_risk_chf: float
    revenue_exposed_chf: float


def _check_ids(kind: str, ids: list[str], valid: Iterable[str]) -> None:
    valid = set(valid)
    unknown = [i for i in ids if i not in valid]
    if unknown:
        raise ValueError(f"Unknown {kind} IDs: {', '.join(unknown)}. Valid: {', '.join(sorted(valid))}.")


def _paths_up(company: Company, part_id: str, cover: int = 0) -> Iterator[tuple[str, int]]:
    """Yield (product_id, cover) for every BOM path from the part up to a product.

    cover holds inventory_days of the subassemblies passed so far, without the part itself.
    """
    for line in company.bom:
        if line.child_id != part_id:
            continue
        parent = line.parent_id
        if parent in company.products:
            yield parent, cover + company.products[parent].finished_goods_days
        else:
            yield from _paths_up(company, parent, cover + company.parts[parent].inventory_days)


def _part_outage(part: Part, via: list[str], outage_days: int | None, company: Company,
                 supplier_ids: set[str], site_ids: set[str]) -> tuple[int, int, str | None]:
    """Return (outage, effective outage, capping alternative) for an affected part."""
    lane_hit = f"lane {part.inbound_lane_id}" in via
    if outage_days is not None:
        outage = outage_days
    else:
        # Only lane hits can reach here without outage_days (checked by the caller).
        outage = company.lanes[part.inbound_lane_id].cape_extra_days or 0
    alt_free = (
        part.alt_supplier_id is not None
        and part.alt_qualification_weeks is not None
        and part.alt_supplier_id not in supplier_ids
        and part.alt_site_id not in site_ids
    )
    if lane_hit or not alt_free:
        return outage, outage, None
    cap = part.alt_qualification_weeks * 7
    return outage, min(outage, cap), part.alt_supplier_id


def compute_exposure(
    company: Company,
    supplier_ids: Iterable[str] = (),
    site_ids: Iterable[str] = (),
    lane_ids: Iterable[str] = (),
    outage_days: int | None = None,
) -> ExposureReport:
    """Apply exposure rules v0. Raises ValueError on unknown IDs or a missing outage."""
    suppliers, sites, lanes = list(supplier_ids), list(site_ids), list(lane_ids)
    _check_ids("supplier", suppliers, company.suppliers)
    _check_ids("site", sites, company.sites)
    _check_ids("lane", lanes, company.lanes)
    if outage_days is not None and outage_days < 0:
        raise ValueError("outage_days must be 0 or more.")
    if outage_days is None:
        if suppliers or sites:
            raise ValueError("outage_days is required when suppliers or sites are hit.")
        no_default = [i for i in lanes if company.lanes[i].cape_extra_days is None]
        if no_default:
            raise ValueError(f"Lanes {', '.join(no_default)} have no Cape route, so no default "
                             "outage; give outage_days.")

    supplier_set, site_set, lane_set = set(suppliers), set(sites), set(lanes)
    affected: list[AffectedPart] = []
    for part in company.parts.values():
        via = []
        if part.primary_site_id in site_set:
            via.append(f"site {part.primary_site_id}")
        if part.primary_supplier_id in supplier_set:
            via.append(f"supplier {part.primary_supplier_id}")
        if part.inbound_lane_id in lane_set:
            via.append(f"lane {part.inbound_lane_id}")
        if not via:
            continue
        outage, effective, cap_by = _part_outage(part, via, outage_days, company, supplier_set, site_set)
        affected.append(AffectedPart(part_id=part.part_id, name=part.name, hit_via=via,
                                     outage_days=outage, effective_outage_days=effective,
                                     capped_by_alternative=cap_by))

    # For each product: (margin, cover, part_id) of every affected part; margin = outage - cover.
    margins: dict[str, list[tuple[int, int, str]]] = {}
    for ap in affected:
        covers: dict[str, int] = {}
        part = company.parts[ap.part_id]
        for product_id, path_cover in _paths_up(company, ap.part_id):
            cover = part.inventory_days + path_cover
            covers[product_id] = min(cover, covers.get(product_id, cover))
        for product_id, cover in covers.items():
            margins.setdefault(product_id, []).append(
                (ap.effective_outage_days - cover, cover, ap.part_id))

    products: list[ProductExposure] = []
    for product_id in sorted(margins):
        product = company.products[product_id]
        margin, cover, driver = max(margins[product_id], key=lambda m: (m[0], -m[1]))
        gap = max(0, margin)
        products.append(ProductExposure(
            product_id=product_id, name=product.name, annual_revenue_chf=product.annual_revenue_chf,
            gap_days=gap, driving_part_id=driver, cover_days=cover,
            revenue_at_risk_chf=product.annual_revenue_chf / 365 * gap))

    return ExposureReport(
        supplier_ids=suppliers, site_ids=sites, lane_ids=lanes, outage_days=outage_days,
        affected_parts=affected, products=products,
        total_revenue_at_risk_chf=sum(p.revenue_at_risk_chf for p in products),
        revenue_exposed_chf=sum(p.annual_revenue_chf for p in products),
    )
