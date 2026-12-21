"""Thin tool functions for the agent. They return short text and never raise on bad input.

Each call is logged on the "sdm.tools" logger so a run can be audited.
"""
import logging
from collections.abc import Callable
from functools import wraps

from sdm.company import Company, default_company
from sdm.exposure import compute_exposure
from sdm.linking import LinkStatus, link_place, link_supplier

log = logging.getLogger("sdm.tools")


def _logged[F: Callable[..., str]](func: F) -> F:
    @wraps(func)
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        log.info("tool %s args=%s kwargs=%s -> %s", func.__name__, args, kwargs,
                 result.splitlines()[0] if result else "")
        return result
    return wrapper  # type: ignore[return-value]


def _as_list(ids: list[str] | str | None) -> list[str]:
    """Accept a single ID given as a string as well as a list."""
    if ids is None:
        return []
    return [ids] if isinstance(ids, str) else list(ids)


def _company() -> Company:
    return default_company()


def _supplier_list(company: Company) -> str:
    return "; ".join(f"{s.supplier_id} {s.name}" for s in company.suppliers.values())


def _describe_supplier(company: Company, supplier_id: str) -> str:
    s = company.suppliers[supplier_id]
    lines = [f"{s.supplier_id} {s.name} ({s.country_hq}, {s.type}). Role: {s.role}."]
    for site in company.sites_of(supplier_id):
        lines.append(f"  site {site.site_id} {site.site_name}, {site.city}, {site.region}, "
                     f"{site.country}: {site.makes_for_us}")
    for part in company.parts_from(supplier_id):
        source = "primary" if part.primary_supplier_id == supplier_id else "alternative"
        lines.append(f"  part {part.part_id} {part.name} ({source} source)")
    lanes = [lane for lane in company.lanes.values() if supplier_id in lane.carriers]
    for lane in lanes:
        lines.append(f"  carrier on lane {lane.lane_id} {lane.name}")
    return "\n".join(lines)


@_logged
def find_supplier(name: str) -> str:
    """Look up one company name from the article among our suppliers and carriers.

    Use it for every company the article names. It returns the supplier ID, its sites,
    the parts it supplies and the lanes it carries. If the name is ambiguous or not found,
    do not guess an ID.
    """
    company = _company()
    if not isinstance(name, str) or not name.strip():
        return f"Error: give a company name as text. Known suppliers: {_supplier_list(company)}."
    link = link_supplier(company, name)
    if link.status is LinkStatus.MATCHED:
        return f"Matched. {link.reason}\n" + _describe_supplier(company, link.supplier_ids[0])
    if link.status is LinkStatus.AMBIGUOUS:
        return (f"Ambiguous: {link.reason} Do not pick one unless the article clearly names it; "
                "otherwise lower your confidence.")
    return f"Not found: {link.reason} Known suppliers: {_supplier_list(company)}."


@_logged
def find_sites(place: str) -> str:
    """Look up a place from the article (plant name, city, region, country) among our supplier sites.

    Use it when the event is tied to a location, such as a fire, storm, earthquake or local
    shutdown. A site ID means only that site is hit; a supplier ID means all its sites.
    """
    company = _company()
    if not isinstance(place, str) or not place.strip():
        return "Error: give a city, region or country as text."
    link = link_place(company, place)
    if link.status is LinkStatus.NOT_FOUND:
        places = sorted({f"{s.city} ({s.region}, {s.country})" for s in company.sites.values()})
        return f"Not found: {link.reason} Places with our sites: {'; '.join(places)}."
    lines = [f"{link.status.value.capitalize().replace('_', ' ')}: {link.reason}"]
    for site_id in link.site_ids:
        site = company.sites[site_id]
        supplier = company.suppliers[site.supplier_id]
        lines.append(f"  site {site.site_id} {site.site_name}, {site.city}, {site.region}, "
                     f"{site.country}; supplier {supplier.supplier_id} {supplier.name}; "
                     f"makes {site.makes_for_us}")
    return "\n".join(lines)


@_logged
def list_lanes() -> str:
    """List our inbound transport lanes with route and carriers.

    Use it for shipping, port, canal or carrier news (for example Suez, Red Sea, a port closure
    or a carrier strike), to decide which lane IDs are hit.
    """
    lines = []
    for lane in _company().lanes.values():
        cape = (f", {lane.cape_extra_days} extra days via the Cape"
                if lane.cape_extra_days is not None else "")
        lines.append(f"{lane.lane_id} {lane.name} ({lane.mode}): {lane.origin} to {lane.destination}; "
                     f"route {', '.join(lane.route)}; carriers {', '.join(lane.carriers)}; "
                     f"{lane.transit_days} transit days{cape}")
    return "\n".join(lines)


@_logged
def get_exposure(
    supplier_ids: list[str] | None = None,
    site_ids: list[str] | None = None,
    lane_ids: list[str] | None = None,
    outage_days: int | None = None,
) -> str:
    """Preview which parts and products are exposed if the given suppliers, sites or lanes are hit.

    Use it after you have found the IDs, to check your selection. outage_days is how long the
    disruption lasts; leave it empty for lane hits to use the extra days via the Cape. The final
    numbers are recomputed by the system from your answer.
    """
    company = _company()
    try:
        report = compute_exposure(company, _as_list(supplier_ids), _as_list(site_ids),
                                  _as_list(lane_ids), outage_days)
    except (ValueError, TypeError) as err:
        return f"Error: {err}"
    if not (report.supplier_ids or report.site_ids or report.lane_ids):
        return "Error: give at least one supplier, site or lane ID."
    if not report.affected_parts:
        return "No parts are affected by these IDs."
    lines = ["Affected parts:"]
    for ap in report.affected_parts:
        cap = f", capped by alternative {ap.capped_by_alternative}" if ap.capped_by_alternative else ""
        lines.append(f"  {ap.part_id} {ap.name}: hit via {', '.join(ap.hit_via)}; "
                     f"effective outage {ap.effective_outage_days} days{cap}")
    lines.append("Products:")
    for p in report.products:
        lines.append(f"  {p.product_id} {p.name}: gap {p.gap_days} days (cover {p.cover_days} days "
                     f"via {p.driving_part_id}), revenue at risk CHF {p.revenue_at_risk_chf:,.0f}")
    lines.append(f"Total revenue at risk CHF {report.total_revenue_at_risk_chf:,.0f}; "
                 f"revenue exposed CHF {report.revenue_exposed_chf:,.0f} per year.")
    return "\n".join(lines)


AGENT_TOOLS = [find_supplier, find_sites, list_lanes, get_exposure]
