# Talgrat Drive Systems AG (fictional)

v1.0, agreed 27 Oct 2026.

Talgrat Drive Systems is an invented company. Its suppliers are real public companies and real sites, but every supply relationship, volume, price and contract is made up for the course project.

## Profile
- Swiss maker of electric drive systems for e-bikes and cargo bikes, plus a small line of industrial servo motors for packaging machines.
- Headquarters and motor assembly in Winterthur (CH); battery and servo assembly in Brno (CZ).
- About 900 employees, revenue CHF 240m a year, customers are European e-bike brands and machine builders.
- One supply chain team of six people. Today they track supplier news by hand (Google Alerts and trade press), which is the gap the monitor fills.

## Products (products.csv)
| ID | Product | Revenue CHF m | Plant |
|---|---|---|---|
| P1 | TD-M90 mid-drive motor | 96 | Winterthur |
| P2 | TD-H45 cargo hub motor | 30 | Winterthur |
| P3 | TD-B750 battery pack | 64 | Brno |
| P4 | TD-C2 display unit | 14 | Winterthur |
| P5 | TD-S400 servo motor and drive | 36 | Brno |

## Data files
- `suppliers.csv`: 23 suppliers, including three logistics providers, with aliases for entity linking (short names, tickers).
- `supplier_sites.csv`: 22 production sites with city, region and country, so a news item about a place can be matched to a site.
- `parts.csv`: 19 parts and subassemblies with commodity, primary and alternative source, qualification time for the alternative, unit cost, lead time, inventory days on hand and inbound lane.
- `bom.csv`: two-level bill of materials (product to subassembly to component).
- `lanes.csv`: five inbound transport lanes, with the extra transit time when ships go round the Cape instead of through Suez.

## Exposure to the five replayed disruptions
The supply base is chosen so that each disruption hits different parts, so the exposure step has something real to find.

| Disruption | Parts hit | Products hit | Revenue exposed CHF m/yr |
|---|---|---|---|
| Renesas Naka fire (Mar 2021) | PT01 motor control MCU, sole source, 45 days | P1, P2, P5 | 162 |
| Texas winter storm (Feb 2021) | PT02 BMS MCU (NXP Austin, alternative ST), PT04 display MCU (Infineon Austin, sole source) | P3, P4 | 78 |
| Suez blockage (Mar 2021) and Red Sea attacks (from Nov 2023) | PT05, PT06, PT07 magnets and PT08 cells, all by sea through Suez | P1, P2, P3, P5 | 226 |
| China rare-earth export controls (Apr 2025) | PT05, PT06, PT07 magnets from Chinese plants | P1, P2, P5 | 162 |

Revenue exposed is the full annual revenue of every product that uses an affected part. The exposure tool should turn this into revenue at risk: days the disruption lasts beyond inventory cover, times daily revenue.

Parts with no exposure (winding wire, bearings, gears, housings, connectors, encoders) give the triage step true negatives: news about Schaeffler or Elektrisola should not raise an alert unless it is a real disruption.

## Look-alike names for entity-linking tests
Renesas vs Renault; Infineon vs Infinera; Samsung SDI vs Samsung Electronics; LG Energy Solution vs LG Electronics; JL Mag vs JL Audio; NXP Austin vs other Austin, Texas employers; Ningbo the port (shipping news) vs Ningbo Yunsheng the supplier.

## Simplifications to state in the presentation
- One static supply base across 2021 to 2025, although the replay spans four years.
- Inventory days are fixed per part, not simulated over time.
- Wafers from Austin are assumed to be assembled and tested in Asia and flown to Zurich.

## Open points
- Sites marked `verified = no` or `partial` in `supplier_sites.csv` still need checking against a source.
- Name check (27 Oct): a web search found no company called Talgrat. Closest is Talga Group, an Australian battery graphite firm, different enough.
- Group to decide: keep the industrial servo line (adds a second customer segment and a Renesas link) or drop it for a simpler story.
