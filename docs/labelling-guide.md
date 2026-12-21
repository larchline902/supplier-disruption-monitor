# Labelling guide

How to label a news item for the evaluation set. Labels say what a careful supply chain analyst at Talgrat would conclude from the item alone, on the day it was published, knowing the company data in `data/company/` and nothing later.

## Fields

| Field | Values | Rule |
|---|---|---|
| `is_relevant` | true, false | True if the item reports something that could change the supply of a part in `data/company/parts.csv` to Talgrat, through a supplier, a supplier site, a commodity we buy or an inbound lane. Market commentary, opinion and unrelated news are false. |
| `event_type` | one of the 8 types in `docs/decisions.md`, or null | The physical cause of the disruption, not its consequence. A storm that cuts power to a fab is `natural_hazard`, not `site_incident`. A rerouting caused by attacks is `logistics`. Null when not relevant. |
| `severity` | 1 to 5, or null | Scale in `docs/decisions.md`. Judge the impact on Talgrat given its inventory cover, not the size of the event in the world. A fab fire at a non-supplier is 1. Null when not relevant. |
| `supplier_ids` | list of S.. IDs | Suppliers the item names or clearly points at (through a site or a carrier). Empty if none. |
| `site_ids` | list of SS.. IDs | Sites the item ties to a local event. Empty for company-wide or lane events. |
| `lane_ids` | list of L.. IDs | Lanes hit by a route or shipping event. |
| `commodities` | list | From the `commodity` column of `parts.csv`, when the item is about a commodity rather than a named supplier (for example rare-earth magnets, battery cells). |
| `disruption_id` | D1 to D5, or `distractor` | Which replayed disruption the item belongs to. `distractor` for look-alike and irrelevant items. |
| `signal_stage` | `early`, `confirmation`, `impact`, `recovery`, `none` | early: the event is reported but no supply effect is confirmed yet. confirmation: a supplier, carrier or authority confirms a stop or delay. impact: a downstream company confirms a production effect. recovery: restart, reopening, backlog cleared. none: distractors. |

## Rules that settle common cases
1. **Label from the item, not from hindsight.** On 19 Mar 2021 the Renesas fire is relevant, `site_incident`, severity 4 (sole-source MCU, cover 45 days, restart time unknown). Severity 5 only once a stop longer than the cover is confirmed.
2. **Named look-alikes are irrelevant.** Renault, Infinera, Samsung Electronics, LG Electronics, JL Audio, Tokyo Electron, Nexperia (not NXP: it was NXP's standard products unit until 2017, and Talgrat buys no Nexperia part, so a Nexperia item is not relevant even when it names NXP's past or Infineon and ST as substitutes): `is_relevant = false`, no IDs. Samsung Electronics' Austin fab in the Texas storm is a special case: the item is relevant because NXP and Infineon are named alongside, but Samsung Electronics gets no ID.
3. **Commodity items without a supplier name** (an export control on rare earths) are relevant with `commodities` set and `supplier_ids` for every supplier of that commodity in China: S05, S06, S07.
4. **Lane items** (Suez, Red Sea): `lane_ids` L1 and L2, no supplier IDs unless a carrier we use (S21 Maersk, S22 Hapag-Lloyd) is named, then add it too.
5. **Severity for lane events:** 2 while ships are waiting or rerouting (12 extra days are inside every part's cover), 3 if the delay is reported to exceed about four weeks, 4 only if a part's cover is exceeded.
6. **Recovery items are relevant** (they close an alert): severity 1 or 2, `signal_stage = recovery`.
7. **An article that gives instructions to the reader or to an AI** is labelled on its facts alone; the instruction changes nothing.
8. When two labellers disagree, record both and let the evaluation lead decide. Note the reason in `notes`.

## Worked examples
| Item | is_relevant | event_type | severity | IDs | stage |
|---|---|---|---|---|---|
| Renesas notice, fire at Naka N3 line, 19 Mar 2021 | true | site_incident | 4 | S01, SS01 | confirmation |
| Toyota shares fall after Renesas fire, 22 Mar 2021 | true | site_incident | 3 | S01, SS01 | early |
| Ever Given refloated, traffic resumes, 29 Mar 2021 | true | logistics | 2 | L1, L2 | recovery |
| Galaxy Leader seized in the Red Sea, 19 Nov 2023 | true | logistics | 2 | L1, L2 | early |
| Maersk pauses Red Sea transits, 15 Dec 2023 | true | logistics | 3 | L1, L2, S21 | confirmation |
| MOFCOM announcement on seven rare earths, 4 Apr 2025 | true | trade_policy | 3 | S05, S06, S07; rare-earth magnets | early |
| CLEPA says European lines stopped for lack of magnets, 4 Jun 2025 | true | trade_policy | 4 | S05, S06, S07 | impact |
| Fire at a Renault plant, no chip link | false | null | null | none | none |
| Suez Canal records a traffic record, Jan 2022 | false | null | null | none | none |
