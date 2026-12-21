# Data

## Company data: v1.0, agreed 27 Oct 2026

`data/company/` describes Talgrat Drive Systems AG, an invented Swiss maker of e-bike drive systems and industrial servo motors (HQ and motor assembly in Winterthur, battery and servo assembly in Brno, revenue CHF 240m). The suppliers and their sites are real companies and real places; every supply relationship, volume, price and contract is invented for the course.

Treat the values as fixed test data. Do not edit them without Fyodor's approval. In `supplier_sites.csv`, `verified = no` or `partial` means the site fact has not been fully checked against a source yet.

| File | Content |
|---|---|
| `suppliers.csv` | 23 suppliers incl. 3 logistics providers; `aliases` holds short names and tickers separated by `; ` |
| `supplier_sites.csv` | 22 production sites with city, region, country, verification flag, note, source URL |
| `parts.csv` | 19 parts and subassemblies: commodity, primary and alternative source, alternative qualification weeks, sole-source flag, unit cost, lead time, inventory days, inbound lane |
| `bom.csv` | two-level bill of materials: product to subassembly to component, `qty_per_parent` |
| `products.csv` | 5 products: annual units, price, revenue, margin, finished-goods days |
| `lanes.csv` | 5 inbound lanes; for sea lanes, transit days via Suez and via the Cape |

IDs: suppliers `S..`, sites `SS..`, parts and subassemblies `PT..`, products `P..`, lanes `L..`. Semicolon-separated lists inside a field use `; `.

## Look-alike names (entity-linking tests)
These must not be linked to our suppliers: Renault (not Renesas), Infinera (not Infineon), Samsung Electronics (not Samsung SDI), LG Electronics (not LG Energy Solution), JL Audio (not JL Mag), Nexperia (not NXP; it was NXP's standard products unit until 2017, added 29 Oct 2026 for the blind window). "Ningbo" alone is a port and a city, not the supplier Ningbo Yunsheng. A bare "Samsung" or "LG" is ambiguous and should be reported as such, not guessed.

## Exposure rules v0 (adopted 27 Oct 2026)
Keep this logic in one place so the group can change it.

Input: what is hit (any of supplier IDs, site IDs, lane IDs) and an outage in days. For a lane, the default outage is the extra transit time via the Cape (`transit_days_via_cape - transit_days`).

1. A part is **affected** if its primary site is hit, its primary supplier is hit (any site), or its inbound lane is hit.
2. **Effective outage** of an affected part: the outage days, but if the part was hit through its supplier or site and has an alternative source that is not hit itself, cap it at `alt_qualification_weeks * 7`. Alternatives do not help against lane hits.
3. **Cover** along each path from the part up to a product: the part's `inventory_days`, plus the `inventory_days` of every subassembly on the path, plus the product's `finished_goods_days`. With several paths to the same product, use the smallest cover.
4. **Gap days** for a product: the largest `max(0, effective outage - cover)` over its affected parts (gaps are not added up).
5. **Revenue at risk** for a product: `annual_revenue_chf / 365 * gap days`. Total = sum over products.
6. **Revenue exposed** (upper bound): full annual revenue of every product containing an affected part, even when the gap is 0.

### Worked examples (rounded to CHF)
| Case | Exposed products | Gap days | Revenue at risk |
|---|---|---|---|
| Site SS01 (Renesas Naka) hit, 90 days | P1, P2, P5 | P1 15, P2 10, P5 15 | P1 3,945,205; P2 821,918; P5 1,479,452; total 6,246,575 |
| Suppliers S05, S06, S07 (Chinese magnet makers) hit, 120 days | P1, P2, P5 | P1 0, P2 45, P5 37 | P2 3,698,630; P5 3,649,315; total 7,347,945 |
| Sites SS02, SS03 (Austin fabs) hit, 120 days | P3, P4 | P3 24, P4 35 | P3 4,208,219; P4 1,342,466; total 5,550,685 |
| Lanes L1, L2 hit, default outage (12 days via the Cape) | P1, P2, P3, P5 | all 0 | 0 |

Why the numbers come out this way: in the Renesas case PT01 is sole source and reaches P1 through PT10 (45 + 10 + 20 = 75 days of cover). In the magnet case PT05 has an alternative (Vacuumschmelze, 70 days to qualify), so P1 is covered, while PT06 has none.

## News corpus
Format and targets in `docs/corpus.md`; labels in `docs/labelling-guide.md`. Ground truth per disruption in `data/ground_truth/disruptions.csv`, with the dated signals and sources in `data/ground_truth/timelines.md`.
