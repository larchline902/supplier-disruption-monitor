"""Deterministic matching of company names to suppliers and of places to supplier sites.

Matching works on word tokens, so it is case-insensitive, ignores punctuation and only
matches whole words ("Renesas" never matches inside "Renesasx"). Short upper-case aliases
such as "ST", "TE" or "VAC" are matched case-sensitively, so "St." or "te" in a text do not
link to a supplier.
"""
import re
import unicodedata
from enum import StrEnum

from pydantic import BaseModel, Field

from sdm.company import Company, Site, Supplier

# Country names for the ISO codes used in the company data.
COUNTRY_NAMES: dict[str, list[str]] = {
    "AT": ["Austria"],
    "CH": ["Switzerland"],
    "CN": ["China", "People's Republic of China", "PRC"],
    "CZ": ["Czech Republic", "Czechia"],
    "DE": ["Germany"],
    "DK": ["Denmark"],
    "FR": ["France"],
    "IT": ["Italy"],
    "JP": ["Japan"],
    "KR": ["South Korea", "Korea"],
    "LT": ["Lithuania"],
    "MX": ["Mexico"],
    "MY": ["Malaysia"],
    "NL": ["Netherlands"],
    "NO": ["Norway"],
    "SE": ["Sweden"],
    "US": ["United States", "United States of America", "USA", "U.S.", "U.S.A."],
}


class LinkStatus(StrEnum):
    MATCHED = "matched"
    AMBIGUOUS = "ambiguous"
    NOT_FOUND = "not_found"


class SupplierLink(BaseModel):
    query: str
    status: LinkStatus
    supplier_ids: list[str] = Field(description="Matched suppliers, or the candidates if ambiguous.")
    reason: str


class SiteLink(BaseModel):
    query: str
    status: LinkStatus
    site_ids: list[str] = Field(description="Matched sites, or the candidates if ambiguous.")
    level: str | None = Field(default=None, description="site, city, region or country")
    reason: str


def _fold(text: str) -> str:
    """Strip accents, so "Isère" and "Isere" compare equal."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def tokens(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9]+", _fold(text))


def _is_short_code(name: str) -> bool:
    """Short upper-case aliases ("ST", "TE", "K+N") are matched case-sensitively."""
    letters = "".join(tokens(name))
    return len(letters) <= 3 and letters.isupper()


def _contains(haystack: list[str], needle: list[str]) -> bool:
    """True if needle appears as a contiguous run of whole tokens in haystack."""
    n = len(needle)
    return n > 0 and any(haystack[i:i + n] == needle for i in range(len(haystack) - n + 1))


def name_in_text(name: str, text: str) -> bool:
    """True if the name appears in the text as whole words."""
    if _is_short_code(name):
        return _contains(tokens(text), tokens(name))
    return _contains([t.lower() for t in tokens(text)], [t.lower() for t in tokens(name)])


def _place_names(company: Company) -> set[str]:
    names: set[str] = set()
    for site in company.sites.values():
        names.update({site.city.lower(), site.region.lower()})
        names.update(n.lower() for n in COUNTRY_NAMES.get(site.country, []))
    return names


def _label(s: Supplier) -> str:
    return f"{s.supplier_id} {s.name}"


def link_supplier(company: Company, name: str) -> SupplierLink:
    """Match a company name (or a short text naming one) to our suppliers.

    matched: the full name or an alias of exactly one supplier appears in the query.
    ambiguous: several suppliers appear, or the query is only part of a supplier name
    (a bare "Samsung" could be any Samsung company).
    not_found: nothing matches, which is the right answer for look-alikes such as
    "Renault" or "Samsung Electronics".
    """
    query = name.strip()
    if not tokens(query):
        return SupplierLink(query=query, status=LinkStatus.NOT_FOUND, supplier_ids=[],
                            reason="Empty name.")

    full = [s for s in company.suppliers.values() if any(name_in_text(n, query) for n in s.names)]
    if len(full) == 1:
        s = full[0]
        hit = next(n for n in s.names if name_in_text(n, query))
        return SupplierLink(query=query, status=LinkStatus.MATCHED, supplier_ids=[s.supplier_id],
                            reason=f"'{hit}' is a name of {_label(s)}.")
    if len(full) > 1:
        return SupplierLink(
            query=query, status=LinkStatus.AMBIGUOUS, supplier_ids=[s.supplier_id for s in full],
            reason="Names of several suppliers appear: " + ", ".join(_label(s) for s in full) + ".")

    lowered = [t.lower() for t in tokens(query)]
    # A single letter is too short to point at any supplier.
    partial = [] if len("".join(lowered)) < 2 else [
        s for s in company.suppliers.values()
        if any(_contains([t.lower() for t in tokens(n)], lowered) for n in s.names)
    ]
    if partial and " ".join(lowered) in _place_names(company):
        return SupplierLink(
            query=query, status=LinkStatus.NOT_FOUND, supplier_ids=[],
            reason=f"'{query}' is a place, not a supplier name (it is only part of "
                   + ", ".join(_label(s) for s in partial) + "). Look it up as a place instead.")
    if partial:
        return SupplierLink(
            query=query, status=LinkStatus.AMBIGUOUS, supplier_ids=[s.supplier_id for s in partial],
            reason=f"'{query}' is only part of a supplier name and could mean another company: "
                   + ", ".join(_label(s) for s in partial) + ".")
    return SupplierLink(query=query, status=LinkStatus.NOT_FOUND, supplier_ids=[],
                        reason=f"No supplier name or alias matches '{query}'.")


# Words in site names that say nothing about where the site is.
GENERIC_SITE_WORDS = {"plant", "plants", "factory", "factories", "fab", "fabs", "site", "works",
                      "and", "the", "of"}


def site_name_phrases(site: Site) -> list[str]:
    """Distinctive phrases in a site name: "Austin fabs (Oak Hill and ATMC)" gives "Oak Hill"
    and "ATMC". Phrases that only repeat the city or region are left out."""
    phrases, run = [], []
    for token in [*tokens(site.site_name), "and"]:
        if token.lower() in GENERIC_SITE_WORDS:
            if run:
                phrases.append(" ".join(run))
            run = []
        else:
            run.append(token)
    places = {site.city.lower(), site.region.lower()}
    return [p for p in phrases if p.lower() not in places]


def link_place(company: Company, place: str) -> SiteLink:
    """Match a place (site name, city, region, country name or code) to our supplier sites.

    The most specific level wins: a site name ("Naka", "Takefu") beats a city, which beats a
    region, which beats a country. Generic words such as "plant" or "fab" in site names are
    ignored. A country with more than one site is ambiguous, because a local event there does
    not hit every site in the country.
    """
    query = place.strip()
    if not tokens(query):
        return SiteLink(query=query, status=LinkStatus.NOT_FOUND, site_ids=[], reason="Empty place.")

    sites = list(company.sites.values())
    hits = [s for s in sites if any(name_in_text(p, query) for p in site_name_phrases(s))]
    if hits:
        names = ", ".join(f"{s.site_name} ({s.city})" for s in hits)
        return SiteLink(query=query, status=LinkStatus.MATCHED, site_ids=[s.site_id for s in hits],
                        level="site", reason=f"Site name match on {names}.")

    for level in ("city", "region"):
        hits = [s for s in sites if name_in_text(getattr(s, level), query)]
        if hits:
            names = sorted({getattr(s, level) for s in hits})
            return SiteLink(query=query, status=LinkStatus.MATCHED,
                            site_ids=[s.site_id for s in hits], level=level,
                            reason=f"{level.capitalize()} match on {', '.join(names)}.")

    def country_hit(code: str) -> bool:
        # Codes such as "IT" or "MY" are also words, so they only match in upper case.
        return _contains(tokens(query), [code]) or any(
            name_in_text(n, query) for n in COUNTRY_NAMES.get(code, []))

    hits = [s for s in sites if country_hit(s.country)]
    if not hits:
        return SiteLink(query=query, status=LinkStatus.NOT_FOUND, site_ids=[],
                        reason=f"No supplier site in a city, region or country matching '{query}'.")
    countries = ", ".join(sorted({s.country for s in hits}))
    ids = [s.site_id for s in hits]
    if len(hits) == 1:
        return SiteLink(query=query, status=LinkStatus.MATCHED, site_ids=ids, level="country",
                        reason=f"Country match on {countries}; it is our only site there.")
    return SiteLink(query=query, status=LinkStatus.AMBIGUOUS, site_ids=ids, level="country",
                    reason=f"Country match on {countries} with {len(hits)} sites. "
                           "Name a city or region unless the event hits the whole country.")
