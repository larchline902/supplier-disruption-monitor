# Blind window, autumn 2025 (MiniLM notes)

65 real news items from 1 Jul to 30 Nov 2025 that the system had never seen: D6 15, D7 23, BX near-misses and look-alikes 27. Labels `checked` (eval/agreement.md, "Blind window"), pre-registered in commit `fc3735f` before any model call on a blind item. Prompts frozen at v2.1; nothing was tuned on these items or after this run. Definitions: `eval/README.md`.

## What was expected

Expected before the run (docs/robustness-plan.md section 1, from the labelling guide): D6 and D7 items are relevant, `logistics`, severity 2 by rule 5 (delays inside the 12 extra days every part's cover absorbs; 3 only where a report says delays beyond about four weeks), lanes L1 for D6 and L1 and L2 for D7, with S21 or S22 when the carrier is named. So the right result is: every port item flagged relevant and linked to its lanes, no alert on D6 or D7 unless an item is labelled 3 or more, and no alert on any BX item.
 By the gold labels: 0 alert-worthy items on D6, 4 on D7, 0 among BX.

## What happened

| Metric | full |
|---|---|
| Relevance precision | 0.90 |
| Relevance recall | 0.97 |
| Relevance F1 | 0.94 |
| Event type accuracy (relevant items) | 97% |
| Severity exact | 84% |
| Severity within one | 97% |
| Linking F1, all IDs | 0.26 |
| Alerts on D6 items (expected 0) | 0 |
| Alerts on D7 items (expected 4) | 2 |
| False alarms on BX items (expected 0) | 0 |
| False alarms per 100 BX items | 0.0 |
| USD per item, all models | 0.00149 |
| Budget trips | 0 |
| Flagged items | 1 |

Threads, full:

- D6 (Typhoons close Shanghai and Ningbo): 15 items, 0 alerts against 0 expected; no alert expected, none raised.
- D7 (Rotterdam lashers' strike): 23 items, 2 alerts against 4 expected; time to alert 0 days (first alert D7-007).

False alarms, full: none.
Flagged items, full: D7-010.
Notes, full: 2 drafted, citations resolving 8 of 8, quotes matching 7 of 7.
Cases opened, full: D7 1.

## Every miss, full (41 items)

| Item | Date | Where | Gold | Predicted | Headline |
|---|---|---|---|---|---|
| D6-001 | 2025-07-28 | linking | natural_hazard sev 2, L1 | natural_hazard sev 2, S05, SS07 | Bad weather keeps bunkering suspended in Zhoushan |
| D6-002 | 2025-07-28 | linking | natural_hazard sev 2, L1, S05, SS07 | natural_hazard sev 2, S05, SS07 | Philippines, Japan, China - Tropical Storm CO-MAY, update (GDACS, JTWC, NDRRMC, media) (ECHO Daily Flash of 28 July 2025) |
| D6-003 | 2025-07-29 | linking | natural_hazard sev 2, L1, S05, SS07 | natural_hazard sev 2, S05, SS07 | East China province prepares for typhoon Co-May's comeback |
| D6-004 | 2025-07-30 | linking | natural_hazard sev 2, L1 | natural_hazard sev 2, none | Typhoon Co-May to hit Shanghai, travel alerts activated |
| D6-005 | 2025-07-30 | linking | natural_hazard sev 2, L1 | natural_hazard sev 2, none | Update: Shanghai Evacuates 280,000 Residents as Tropical Storm Arrives |
| D6-006 | 2025-07-30 | linking | natural_hazard sev 2, L1, S05, SS07 | natural_hazard sev 2, S05, SS07 | Typhoon Co-May makes landfall in Zhoushan, China |
| D6-007 | 2025-07-31 | linking | natural_hazard sev 1, L1 | natural_hazard sev 2, none | Typhoon Co-may brings strong winds, rainfall |
| D6-008 | 2025-07-31 | linking | natural_hazard sev 2, L1 | natural_hazard sev 2, S05, S23, SS07 | Typhoon Co-May disrupts port operations and transportation in eastern China |
| D6-009 | 2025-08-05 | linking | natural_hazard sev 2, L1, S22 | natural_hazard sev 2, S05, S22, SS07 | Typhoon delays a million containers on Yangtze |
| D6-010 | 2025-08-06 | linking | natural_hazard sev 2, L1, S22 | natural_hazard sev 2, S05, S22, SS07 | Over 1 Million TEUs Delayed in Yangtze River Delta Due to Typhoon Khanun |
| D6-011 | 2025-08-07 | linking | natural_hazard sev 2, L1, L2 | natural_hazard sev 2, S23 | Port operational updates from around the world (1 – 7 August 2025) |
| D6-012 | 2025-08-13 | linking | natural_hazard sev 2, L1 | natural_hazard sev 2, S05, SS07 | FREIGHT MARKET UPDATE / WEEK 33 / 2025 |
| D6-013 | 2025-08-27 | linking | natural_hazard sev 2, L1 | natural_hazard sev 2, none | FREIGHT MARKET UPDATE / WEEK 35 / 2025 |
| D6-014 | 2025-09-03 | linking | natural_hazard sev 1, L1 | natural_hazard sev 1, none | Shanghai Port handles record 5.02 million TEUs in August |
| D7-001 | 2025-10-07 | linking | labour sev 2, L1, L2 | labour sev 2, none | Sjorders Rotterdamse haven staken vanaf woensdag 48 uur |
| D7-002 | 2025-10-08 | linking | labour sev 2, L1, L2 | labour sev 2, none | Haven ligt stil door 48-uursstaking sjorders bij ILS en Matrans |
| D7-003 | 2025-10-08 | linking | labour sev 2, L1, L2, S21 | labour sev 2, S21 | Strike action of lashing companies in Rotterdam |
| D7-004 | 2025-10-08 | linking | labour sev 2, L1, L2, S21 | labour sev 2, S21 | Port of Rotterdam lashing strike to disrupt vessel operations |
| D7-005 | 2025-10-08 | linking | labour sev 2, L1, L2 | labour sev 2, none | 48-Hour Lashing Strike Halts Container Operations at Port of Rotterdam |
| D7-006 | 2025-10-08 | linking | labour sev 2, L1, L2 | labour sev 3, none | Stevedores' strike brings container terminals in Rotterdam to a halt |
| D7-007 | 2025-10-08 | alert, linking | labour sev 2, L1, L2, S21, S22 | labour sev 3, S21, S22 | Rotterdam Containerships Brought to Halt by Lashers' Strike |
| D7-008 | 2025-10-09 | linking | labour sev 2, L1, L2 | labour sev 2, none | Ship Backlog Grows Amidst Lashers' Strike at Rotterdam Port |
| D7-009 | 2025-10-10 | alert, linking | labour sev 3, L1, L2 | labour sev 2, none | Rotterdam port lashers to continue strike for undefined period of time, union says |
| D7-010 | 2025-10-10 | linking | labour sev 3, L1, L2, S21 | labour sev 3, S21 | Rotterdam Container Ops Remains at Standstill as Lashers Extend Strike |
| D7-011 | 2025-10-10 | alert, linking | labour sev 3, L1, L2 | labour sev 3, none | Entrepreneurs file emergency lawsuit to halt Port of Rotterdam strike |
| D7-012 | 2025-10-10 | alert, linking | labour sev 3, L1, L2 | labour sev 3, none | [Update] Indefinite Lasher Strike Brings Rotterdam Port to a Standstill as Antwerp Faces Pilot Walkout |
| D7-013 | 2025-10-11 | linking | labour sev 2, L1, L2 | labour sev 2, none | Rotterdam port lashers to suspend strike from Monday |
| D7-014 | 2025-10-13 | linking | labour sev 2, L1, L2 | labour sev 2, none | Court orders end to Rotterdam dockworkers' strike until Friday |
| D7-015 | 2025-10-13 | linking | labour sev 2, L1, L2 | labour sev 2, none | Striking Rotterdam dock workers back to work after court order |
| D7-016 | 2025-10-13 | linking | labour sev 2, L1, L2 | labour sev 2, S23 | Update - 13 October: Rotterdam Port strike suspended |
| D7-017 | 2025-10-17 | linking | labour sev 2, L1, L2 | labour sev 2, none | Rotterdam dockworkers suspend strike after collective labor agreement is reached |
| D7-018 | 2025-10-17 | linking | labour sev 2, L1, L2 | labour sev 2, none | Port of Rotterdam strike comes to an end: Agreement reached after 7-day stoppage |
| D7-019 | 2025-10-17 | linking | labour sev 2, L1, L2 | labour sev 2, none | Port of Rotterdam Strike - October 17, 2025 |
| D7-020 | 2025-10-20 | linking | labour sev 1, L1, L2 | labour sev 1, none | Rotterdam lashers' strike wins new agreement |
| BX-014 | 2025-10-21 | relevance | not relevant | trade_policy sev 2, S03 | Europe Auto Industry Braces for Chip Disruption Within Days |
| BX-015 | 2025-10-23 | relevance | not relevant | trade_policy sev 2, none | Car giant VW warns of production hit from Nexperia chips row |
| D7-021 | 2025-10-24 | linking | labour sev 2, L1, L2, S22 | labour sev 2, S22 | Potential Port Delays in the Netherlands and Belgium |
| BX-019 | 2025-10-29 | relevance | not relevant | trade_policy sev 2, S01, S03, S04 | Explainer: Why Nexperia is at the centre of an autos chip crisis |
| D7-022 | 2025-10-31 | linking | labour sev 1, L1, L2 | labour sev 2, none | Netherlands - Port of Rotterdam strike suspended after wage agreement - October 31, 2025 |
| D7-023 | 2025-11-18 | relevance | labour sev 1, L1, L2 | not relevant | Union members approve new deal for Rotterdam lashing companies |
| D6-015 | 2025-11-21 | relevance | not relevant | natural_hazard sev 2, S05, SS07 | Early warning system secures cargo throughput of largest port |

