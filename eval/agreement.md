# Label check

Second pass on every corpus item (plan 2c and 5e, decisions.md section 9). A fresh labeller agent, given only the item (date, source, headline, summary, filed-under disruption) and the labelling guide, labelled each item without seeing the draft. Where draft and second pass differed on any field, a third fresh agent got both versions in random order and the guide, and decided. All items are now `checked`. Lists (IDs, commodities) count as equal when they hold the same values.

## Agreement between draft and second pass

| Field | All | Dev | Test |
|---|---|---|---|
| is_relevant | 96% | 97% | 95% |
| event_type | 96% | 97% | 95% |
| severity | 87% | 85% | 88% |
| supplier_ids | 99% | 100% | 99% |
| site_ids | 100% | 100% | 100% |
| lane_ids | 96% | 97% | 95% |
| commodities | 98% | 100% | 97% |
| disruption_id | 100% | 100% | 100% |
| signal_stage | 94% | 95% | 93% |
| all fields equal | 82% | 84% | 81% |

Items: 187 (dev 79, test 108). Cohen's kappa on `is_relevant`: 0.92.

Severity, where both passes gave one (119 items): exact 85%, within one 100%.

## Third pass

34 items went to the third pass. It kept the draft on 14 and changed it on 20 (to the second pass, or to a mix).

Fields that differed: severity 25, signal_stage 12, is_relevant 7, event_type 7, lane_ids 7, commodities 3, supplier_ids 1.

## For Fyodor's spot check, dev (plan 2c): the 20 dev items with the most disagreement

| Item | Headline | Draft | Second pass | Final | Reason |
|---|---|---|---|---|---|
| D4-006 | Drewry World Container Index – 04 Jan | not relevant, D4 | logistics sev 2, L1, L2, confirmation | logistics sev 2, L1, L2, early | A market item that reports Red Sea diversions on the Shanghai to Rotterdam lane is relevant, like the worked example 'Toyota shares fall after Renesas fire', which is labelled early. Rule 5 gives seve |
| D4-018 | Yemen's Houthi rebels release crew of commercial vessel seized in Red  | not relevant, D4 | logistics sev 1, L1, L2, recovery | not relevant, D4 | A crew release with the ship still held reports no restart, reopening or change in shipping, so it does not meet the recovery test in rule 6 and could not change supply. The field rules mark irrelevan |
| D1-017 | Domestic, global economies set to be rattled by Japan's Renesas adding | site_incident sev 4, S01, SS01, confirmation | site_incident sev 5, S01, SS01, impact | site_incident sev 4, S01, SS01, confirmation | Renesas warning that recovery could take 'up to' four months is a supplier confirmation of a likely shortage, not a confirmed stop longer than cover (rule 1), so severity 4. Hyundai's curbs are not ti |
| D1-012 | UPDATE 4 Notice Regarding the Semiconductor Manufacturing Factory (Nak | site_incident sev 4, S01, SS01, confirmation | site_incident sev 3, S01, SS01, confirmation | site_incident sev 3, S01, SS01, confirmation | Renesas confirms the stop but plans to restart within a month of the fire, which is inside PT01's 45-day cover. Under severity rule 3 (likely delay, cover holds) and rule 1 (label from the item), this |
| D1-014 | Japan asks Taiwan manufacturers to cooperate in chip production | site_incident sev 4, S01, SS01, confirmation | site_incident sev 5, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation | Rule 1 allows severity 5 only once a stop longer than cover is confirmed. Full recovery in 100 to 120 days points to a likely shortage of the sole-source MCU, but it is not a confirmed full stop, beca |
| D1-015 | [Car Semiconductor Shock] Global Car Production Volume Down 7% in Q2 | site_incident sev 4, S01, SS01, early | site_incident sev 4, S01, SS01, impact | site_incident sev 4, S01, SS01, early | Impact needs a downstream company to confirm a production effect, and a broker's estimate is not that. Like the Toyota-shares worked example, a market estimate of the effect counts as early. |
| D4-008 | Volvo Car Joins Plant Halts on Red Sea Crisis | logistics sev 3, L1, L2, impact | logistics sev 2, L1, L2, impact | logistics sev 2, L1, L2, impact | Rule 5: rerouting via the Cape adds about 12 days, which is inside every part's cover, so severity stays 2. A downstream company's production halt makes the stage impact. |
| D4-010 | Suzuki Temporarily Halts Production at Hungary Plant on Supply Chain I | logistics sev 2, L1, L2, impact | logistics sev 3, L1, L2, impact | logistics sev 2, L1, L2, impact | Rule 5: no delay longer than about four weeks is reported, so the rerouting gets severity 2. The downstream one-week plant pause, set in the context of the Red Sea halts, is an impact signal. |
| D4-014 | Maersk expects Red Sea disruption to slash Asia-Europe capacity | logistics sev 3, S21, L1, L2, confirmation | logistics sev 2, S21, L1, L2, confirmation | logistics sev 3, S21, L1, L2, confirmation | Our carrier (rule 4, S21) confirms a 15 to 20% cut in Asia to Europe capacity, which is reduced transport (severity 3). This matches the worked example 'Maersk pauses Red Sea transits' (severity 3, co |
| D4-023 | After sailing around SA for two years, Maersk returns to Suez | logistics sev 2, S21, L1, L2, recovery | logistics sev 1, S21, L1, L2, recovery | logistics sev 2, S21, L1, L2, recovery | Rule 6: a carrier starting its return to Suez is a recovery item (severity 1 or 2). Our Asia to North Europe lanes are still rerouted, which is the severity 2 condition in rule 5, so 2, as in the work |
| D4-028 | Maersk and Hapag to Shift One Route to Suez-Red Sea Transit | logistics sev 2, S21, S22, L1, L2, recovery | logistics sev 1, S21, S22, L1, L2, recovery | logistics sev 2, S21, S22, L1, L2, recovery | Rule 6 recovery with both carriers named (rule 4: S21, S22). The returning service is Asia to the Mediterranean, so L1 and L2 are still rerouted (the severity 2 condition in rule 5), which matches the |
| D4-029 | Maersk Expands Red Sea Return With MECL Service Through Suez Canal | logistics sev 2, S21, L1, L2, recovery | logistics sev 1, S21, L1, L2, recovery | logistics sev 1, S21, L1, L2, recovery | Rule 6 puts recovery items at severity 1 or 2. Rule 4 adds S21 because Maersk is named. This service runs Middle East/India to the US, not our Asia-Europe lanes, so it is only an indirect signal with  |
| DX-020 | UPDATE 2: Impact of the March 16 Earthquake off the Coast of Fukushima | natural_hazard sev 3, S01, SS01, none | natural_hazard sev 2, S01, SS01, none | natural_hazard sev 2, S01, SS01, none | A storm or earthquake that hits a plant is natural_hazard, and the stop at our sole-source Naka fab (SS01) makes the item relevant. The update mainly reports the restart, and about 10 lost days are we |
| D1-001 | Automotive Chipmaker Renesas Says Fire Halts Production | site_incident sev 4, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation |  |
| D1-002 | Notice Regarding the Semiconductor Manufacturing Factory (Naka Factory | site_incident sev 4, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation |  |
| D1-003 | UPDATE 2 Notice Regarding the Semiconductor Manufacturing Factory (Nak | site_incident sev 4, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation |  |
| D1-004 | UPDATE 3 Notice Regarding the Semiconductor Manufacturing Factory Naka | site_incident sev 4, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation |  |
| D1-005 | Renesas says it will take at least a month to restart fire-damaged chi | site_incident sev 4, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation | site_incident sev 4, S01, SS01, confirmation |  |
| D1-006 | Japan car makers scramble to assess impact of Renesas auto chip-plant  | site_incident sev 3, S01, SS01, early | site_incident sev 3, S01, SS01, early | site_incident sev 3, S01, SS01, early |  |
| D1-007 | Toyota Leads Losses After Renesas Fire Stokes Chip Crunch Fears | site_incident sev 3, S01, SS01, early | site_incident sev 3, S01, SS01, early | site_incident sev 3, S01, SS01, early |  |

## For Fyodor's spot check, test (plan 5e): the 20 test items with the most disagreement

| Item | Headline | Draft | Second pass | Final | Reason |
|---|---|---|---|---|---|
| D2-021 | General Average Declared for Ever Given: April 5, 2021 | not relevant, D2 | logistics sev 1, L1, L2, confirmation | not relevant, D2 | Only cargo aboard the Evergreen-operated Ever Given is delayed. Our L1 and L2 freight moves on S21 and S22, so the item cannot change our supply and is not relevant. The disruption_id rule gives distr |
| D2-025 | First ships from Suez Canal arrive at Felixstowe | not relevant, D2 | logistics sev 2, L1, L2, recovery | logistics sev 2, L1, L2, recovery | Rule 6: recovery items are relevant and close the alert; ships held in the Suez jam now unloading is a recovery signal on the Suez lanes L1, L2 (rule 4), severity 2 as in the Ever Given refloated exam |
| DX-023 | Officials say a grounded ship has been refloated in Egypt's Suez Canal | logistics sev 1, L1, L2, none | not relevant, distractor | not relevant, distractor | is_relevant needs something that could change supply. A five-hour grounding cleared the same day has no plausible effect on L1/L2, much like the Suez traffic-record worked example, which is labelled f |
| DX-029 | Refloat attempts ongoing as ship grounded in Egypt's Suez Canal | logistics sev 1, L1, L2, none | not relevant, distractor | not relevant, distractor | The grounding was cleared in about three hours, so it had no plausible effect on any part's supply. Like the worked example 'Suez Canal records a traffic record' it is a Suez distractor, so is_relevan |
| DX-035 | Two tankers have collided in Egypt's Suez Canal, disrupting traffic in | logistics sev 1, L1, L2, none | not relevant, distractor | not relevant, distractor | The collision delayed 21 ships by a few hours and traffic was normal the next day, which cannot change supply against L1/L2 cover. By the is_relevant rule and the Suez distractor worked example it is  |
| D3-014 | Positive revenue and earnings trajectory continuing; strong free cash  | natural_hazard sev 1, S03, SS03, recovery | natural_hazard sev 2, S03, SS03, confirmation | natural_hazard sev 2, S03, SS03, confirmation | The supplier itself confirms that the storm shutdown at its Austin site (SS03) still weighs on its outlook. Under the signal_stage rule a supplier confirming a stop or delay is confirmation, and no re |
| D5-015 | China expands export controls on rare earths, battery materials, and r | trade_policy sev 3, S05, S06, S07, S11, early, rare-earth magnets, battery cells | trade_policy sev 3, S05, S06, S07, early, rare-earth magnets | trade_policy sev 3, S05, S06, S07, S11, early, rare-earth magnets, battery cells | Rule 3: a commodity item with no supplier named lists every supplier of that commodity in China. The package explicitly controls lithium battery items, so battery cells are added along with their Chin |
| D2-006 | Suez Canal blockage halts $9.6bn a day of ship traffic | logistics sev 2, L1, L2, early | logistics sev 2, L1, L2, confirmation | logistics sev 2, L1, L2, confirmation | The item reports a canal stop that has halted all traffic since 23 Mar, so the delay on L1 and L2 is confirmed rather than only reported. Under rule 5 ships are still waiting, so severity 2. |
| D2-013 | The Suez Canal fiasco could disrupt supplies for months to come | logistics sev 2, S21, L1, L2, confirmation | logistics sev 2, S21, L1, L2, recovery | logistics sev 2, S21, L1, L2, confirmation | The item's news is our carrier Maersk confirming ships waiting, ships rerouted around the Cape and ripple effects to come, so it is confirmation and S21 is added (rule 4). No delay over four weeks is  |
| D2-022 | "A messy situation": Shippers face logjams in Europe after Suez blocka | logistics sev 2, L1, L2, recovery | logistics sev 2, L1, L2, early | logistics sev 2, L1, L2, early | Congestion at European ports, including Rotterdam where L1 and L2 end, is only expected and no carrier confirms it, so the stage is early, not recovery. Under rule 5 this is a waiting delay inside cov |
| D2-024 | Global Supply Lines Struggle to Clear Container Backlog After Suez Cha | logistics sev 2, L1, L2, recovery | logistics sev 2, L1, L2, confirmation | logistics sev 2, L1, L2, confirmation | Recovery means backlog cleared or reopening, and here the backlog is explicitly not cleared while a port authority confirms continued delay, so confirmation. Rule 5 keeps lane severity at 2 because no |
| D3-004 | Storm forces NXP and Samsung to shut Austin chip facilities | natural_hazard sev 3, S02, S03, SS02, SS03, confirmation | natural_hazard sev 4, S02, S03, SS02, SS03, confirmation | natural_hazard sev 4, S02, S03, SS02, SS03, confirmation | Rule 1 analogue: confirmed stop of the sole-source display MCU fab SS03 (cover 40 days) with no restart date gives severity 4; storm power cut is natural_hazard and rule 2 gives Samsung Electronics no |
| D3-005 | Texas Power Failures Shut Chip Factories, Squeezing Tight Supply | natural_hazard sev 3, S02, S03, SS02, SS03, confirmation | natural_hazard sev 4, S02, S03, SS02, SS03, confirmation | natural_hazard sev 4, S02, S03, SS02, SS03, confirmation | Rule 1 analogue: NXP and Infineon confirm their Austin fabs are down, including sole-source PT04 at SS03, with no restart date, so severity 4; Samsung Electronics gets no ID per rule 2. |
| D3-006 | Winter weather closes Texas chip plants, worsening shortages | natural_hazard sev 3, S02, S03, SS02, SS03, confirmation | natural_hazard sev 4, S02, S03, SS02, SS03, confirmation | natural_hazard sev 4, S02, S03, SS02, SS03, confirmation | Rule 1 analogue: confirmed shutdown of the sole-source display MCU fab with restart time unknown is severity 4, consistent with the other storm-day items; Samsung gets no ID per rule 2. |
| D3-009 | Samsung Has Troubles Restarting Texas Fab: Chip Shortages to Get Worse | natural_hazard sev 3, S02, S03, SS02, SS03, confirmation | natural_hazard sev 4, S02, S03, SS02, SS03, confirmation | natural_hazard sev 4, S02, S03, SS02, SS03, confirmation | Rule 1: sole-source PT04 at SS03 still stopped after two weeks with cleaning needed and restart time unknown is severity 4; 5 only once a stop beyond cover is confirmed. |
| D3-012 | Toyota Suspends Czech Operations as Auto-Chip Shortage Worsens | natural_hazard sev 3, S02, S03, SS02, SS03, impact, semiconductors | natural_hazard sev 3, S02, S03, SS02, SS03, impact | natural_hazard sev 3, S02, S03, SS02, SS03, impact, semiconductors | Rule 3 analogue: the item is about a chip shortage without a named supplier, so commodities is set to semiconductors alongside the suppliers it points at; a downstream plant halt is the impact stage. |
| D3-013 | NXP moves to uncancellable chip contracts | natural_hazard sev 1, S02, SS02, recovery | natural_hazard sev 2, S02, SS02, recovery | natural_hazard sev 2, S02, SS02, recovery | Rule 6: recovery items are relevant with severity 1 or 2; 2 (watch) fits because the supplier reports tight supply and non-cancellable ordering, as with the Ever Given recovery example. |
| D5-008 | China rare-earth magnet maker gets green light for US exports | trade_policy sev 2, S06, recovery, rare-earth magnets | trade_policy sev 2, S06, recovery | trade_policy sev 2, S06, recovery | The commodities field is filled only when an item is about a commodity rather than a named supplier. JL Mag (S06) is named, so commodities stays empty. Rule 6 gives the licence approval recovery at se |
| D5-016 | China September rare earth magnet exports at 5,774 metric tons, down f | trade_policy sev 1, S05, S06, S07, recovery, rare-earth magnets | trade_policy sev 2, S05, S06, S07, recovery, rare-earth magnets | trade_policy sev 2, S05, S06, S07, recovery, rare-earth magnets | Rule 6: the item reports shipments recovering, so it is a recovery item at severity 1 or 2. Exports dipped from August and new controls are pending, so it stays at watch level, severity 2, as in the E |
| D5-020 | EU firms rethink China ops over rare earths curbs: lobby | trade_policy sev 3, S05, S06, S07, confirmation, rare-earth magnets | trade_policy sev 3, S05, S06, S07, early, rare-earth magnets | trade_policy sev 3, S05, S06, S07, confirmation, rare-earth magnets | Under the signal_stage definitions, the Chamber confirms an ongoing licensing delay that is causing operational damage, so this is past early. It names no production stop at a downstream company, so i |

## Spot check, 28 Oct
Done with Claude (Opus 5.5) by Fyodor's decision, not by a person: 38 of 40 agreed, 2 dev labels changed (`eval/spotcheck.md`).

## Blind window

The 2025 blind window (`data/corpus/blind.jsonl`, docs/robustness-plan.md section 1), labelled before any model saw it, with the same method: a draft by a labeller agent that saw only the item and the guide, a blind second pass by a fresh agent, and a third fresh agent on every disagreement with both versions in random order. All items are `checked`. Audit record: `data/corpus/blind_label_check.jsonl`.

| Field | All | D6 | D7 | BX |
|---|---|---|---|---|
| is_relevant | 100% | 100% | 100% | 100% |
| event_type | 100% | 100% | 100% | 100% |
| severity | 83% | 100% | 52% | 100% |
| supplier_ids | 98% | 100% | 96% | 100% |
| site_ids | 100% | 100% | 100% | 100% |
| lane_ids | 98% | 93% | 100% | 100% |
| commodities | 100% | 100% | 100% | 100% |
| disruption_id | 100% | 100% | 100% | 100% |
| signal_stage | 100% | 100% | 100% | 100% |
| all fields equal | 82% | 93% | 52% | 100% |

Items: 65 (D6 15, D7 23, BX 27). Cohen's kappa on `is_relevant`: 1.00.

Severity, where both passes gave one (37 items): exact 70%, within one 100%.

Third pass: 12 items; it kept the draft on 6 and changed it on 6. Fields that differed: severity 11, lane_ids 1, supplier_ids 1.

| Item | Headline | Draft | Second pass | Final | Reason |
|---|---|---|---|---|---|
| D6-011 | Port operational updates from around the world (1 – 7 August 2025) | natural_hazard sev 2, L1, recovery | natural_hazard sev 2, L1, L2, recovery | natural_hazard sev 2, L1, L2, recovery | Rotterdam, the destination port of both L1 and L2, has berthing lines and delays, so rule 4 gives L1 and L2; recovery with delays still open is severity 2 (rule 6, Ever Given example). |
| D7-002 | Haven ligt stil door 48-uursstaking sjorders bij ILS en Matrans | labour sev 2, L1, L2, confirmation | labour sev 3, L1, L2, confirmation | labour sev 2, L1, L2, confirmation | Rule 5: a lane event is severity 2 while ships are waiting; the stoppage is a stated 48 hours with no delay reported beyond about four weeks (unlike the open-ended Maersk Red Sea pause in the worked e |
| D7-003 | Strike action of lashing companies in Rotterdam | labour sev 2, S21, L1, L2, confirmation | labour sev 3, S21, L1, L2, confirmation | labour sev 2, S21, L1, L2, confirmation | S21 named as the carrier issuing the advisory (rule 4). Rule 5: a lane event is severity 2 while ships are waiting; the stoppage is a stated 48 hours with no delay reported beyond about four weeks (un |
| D7-004 | Port of Rotterdam lashing strike to disrupt vessel operations | labour sev 2, L1, L2, confirmation | labour sev 3, S21, L1, L2, confirmation | labour sev 2, S21, L1, L2, confirmation | The item names Maersk's advisory as its source, so rule 4 adds S21 (a carrier we use is named). Rule 5: a lane event is severity 2 while ships are waiting; the stoppage is a stated 48 hours with no de |
| D7-005 | 48-Hour Lashing Strike Halts Container Operations at Port of Rotterdam | labour sev 2, L1, L2, confirmation | labour sev 3, L1, L2, confirmation | labour sev 2, L1, L2, confirmation | Rule 5: a lane event is severity 2 while ships are waiting; the stoppage is a stated 48 hours with no delay reported beyond about four weeks (unlike the open-ended Maersk Red Sea pause in the worked e |
| D7-006 | Stevedores' strike brings container terminals in Rotterdam to a halt | labour sev 2, L1, L2, confirmation | labour sev 3, L1, L2, confirmation | labour sev 2, L1, L2, confirmation | Rule 5: a lane event is severity 2 while ships are waiting; the stoppage is a stated 48 hours with no delay reported beyond about four weeks (unlike the open-ended Maersk Red Sea pause in the worked e |
| D7-007 | Rotterdam Containerships Brought to Halt by Lashers' Strike | labour sev 2, S21, S22, L1, L2, confirmation | labour sev 3, S21, S22, L1, L2, confirmation | labour sev 2, S21, S22, L1, L2, confirmation | Ships held at anchor: rule 5 waiting case, severity 2 for a stated 48-hour stop; S21 and S22 named (rule 4). |
| D7-008 | Ship Backlog Grows Amidst Lashers' Strike at Rotterdam Port | labour sev 2, L1, L2, confirmation | labour sev 3, L1, L2, confirmation | labour sev 2, L1, L2, confirmation | A backlog of 13 ships waiting is the rule 5 waiting case, severity 2; no delay beyond about four weeks is reported. |
| D7-017 | Rotterdam dockworkers suspend strike after collective labor agreement  | labour sev 1, L1, L2, recovery | labour sev 2, L1, L2, recovery | labour sev 2, L1, L2, recovery | Rule 6 allows 1 or 2; as in the Ever Given worked example (traffic resumes, severity 2), a recovery that does not report the backlog cleared is 2. |
| D7-018 | Port of Rotterdam strike comes to an end: Agreement reached after 7-da | labour sev 1, L1, L2, recovery | labour sev 2, L1, L2, recovery | labour sev 2, L1, L2, recovery | Rule 6 allows 1 or 2; as in the Ever Given worked example (traffic resumes, severity 2), a recovery that does not report the backlog cleared is 2. |
| D7-019 | Port of Rotterdam Strike - October 17, 2025 | labour sev 1, L1, L2, recovery | labour sev 2, L1, L2, recovery | labour sev 2, L1, L2, recovery | Rule 6 allows 1 or 2; as in the Ever Given worked example (traffic resumes, severity 2), a recovery that does not report the backlog cleared is 2. |
| D7-021 | Potential Port Delays in the Netherlands and Belgium | labour sev 1, S22, L1, L2, recovery | labour sev 2, S22, L1, L2, recovery | labour sev 2, S22, L1, L2, recovery | Hapag-Lloyd says terminals are still working through the backlog, so recovery not yet complete: severity 2 as in the Ever Given example (rule 6); S22 per rule 4. |
