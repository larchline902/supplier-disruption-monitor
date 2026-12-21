# Label spot check (plan 2c and 5e)

On 28 Oct 2026, by Fyodor's decision, the spot check that the plan gave to a person was done with Claude (Opus 5.5): the 20 dev and 20 test items where the two labelling passes disagreed most (`eval/agreement.md`), each read against `docs/labelling-guide.md` from the item alone. So the labels are checked by models three times, and no person has verified them. This is stated wherever the labels are used.

## Result
38 of 40 labels agreed, 2 changed, both on dev:

| Item | Change |
|---|---|
| D4-029 | severity 1 to 2: same situation as D4-023 and D4-028 (Maersk returns a service that is not on our lanes, so L1 and L2 are still rerouted, the severity 2 condition of rule 5) |
| D1-004 | severity 4 to 3: the restart is targeted within one month, inside PT01's 75-day cover; rule 1 gives 4 only while the restart time is unknown, and D1-012 with the same news is 3 |

The changes make the labels consistent with each other and with rules 1 and 5; none comes from looking at model output. The dev results were rescored from the recorded outputs with no model calls: the full system's exact severity match on dev goes from 78% to 75% (the model had predicted the old values on both). Relevance, event type, severity within one, linking, alerts and warning times are unchanged. No test item changed, so the final test results stand as recorded.

A third change was considered and dropped: DX-020 (Renesas restart after the 2022 quake) is relevant but a distractor, and the validator keeps stage `none` for every distractor, as the guide's stage definition says.

## All 40 items

| Item | Split | Final label | Verdict |
|---|---|---|---|
| D4-006 | dev | logistics, severity 2, L1 L2, early | agree |
| D4-018 | dev | not relevant | agree |
| D1-017 | dev | site_incident, severity 4, S01 SS01, confirmation | agree |
| D1-012 | dev | site_incident, severity 3, S01 SS01, confirmation | agree |
| D1-014 | dev | site_incident, severity 4, S01 SS01, confirmation | agree |
| D1-015 | dev | site_incident, severity 4, S01 SS01, early | agree |
| D4-008 | dev | logistics, severity 2, L1 L2, impact | agree |
| D4-010 | dev | logistics, severity 2, L1 L2, impact | agree |
| D4-014 | dev | logistics, severity 3, S21 L1 L2, confirmation | agree |
| D4-023 | dev | logistics, severity 2, S21 L1 L2, recovery | agree |
| D4-028 | dev | logistics, severity 2, S21 S22 L1 L2, recovery | agree |
| D4-029 | dev | logistics, severity 1, S21 L1 L2, recovery | changed |
| DX-020 | dev | natural_hazard, severity 2, S01 SS01, none | agree |
| D1-001 | dev | site_incident, severity 4, S01 SS01, confirmation | agree |
| D1-002 | dev | site_incident, severity 4, S01 SS01, confirmation | agree |
| D1-003 | dev | site_incident, severity 4, S01 SS01, confirmation | agree |
| D1-004 | dev | site_incident, severity 4, S01 SS01, confirmation | changed |
| D1-005 | dev | site_incident, severity 4, S01 SS01, confirmation | agree |
| D1-006 | dev | site_incident, severity 3, S01 SS01, early | agree |
| D1-007 | dev | site_incident, severity 3, S01 SS01, early | agree |
| D2-021 | test | not relevant | agree |
| D2-025 | test | logistics, severity 2, L1 L2, recovery | agree |
| DX-023 | test | not relevant | agree |
| DX-029 | test | not relevant | agree |
| DX-035 | test | not relevant | agree |
| D3-014 | test | natural_hazard, severity 2, S03 SS03, confirmation | agree |
| D5-015 | test | trade_policy, severity 3, S05 S06 S07 S11, early | agree |
| D2-006 | test | logistics, severity 2, L1 L2, confirmation | agree |
| D2-013 | test | logistics, severity 2, S21 L1 L2, confirmation | agree |
| D2-022 | test | logistics, severity 2, L1 L2, early | agree |
| D2-024 | test | logistics, severity 2, L1 L2, confirmation | agree |
| D3-004 | test | natural_hazard, severity 4, S02 S03 SS02 SS03, confirmation | agree |
| D3-005 | test | natural_hazard, severity 4, S02 S03 SS02 SS03, confirmation | agree |
| D3-006 | test | natural_hazard, severity 4, S02 S03 SS02 SS03, confirmation | agree |
| D3-009 | test | natural_hazard, severity 4, S02 S03 SS02 SS03, confirmation | agree |
| D3-012 | test | natural_hazard, severity 3, S02 S03 SS02 SS03, impact | agree |
| D3-013 | test | natural_hazard, severity 2, S02 SS02, recovery | agree |
| D5-008 | test | trade_policy, severity 2, S06, recovery | agree |
| D5-016 | test | trade_policy, severity 2, S05 S06 S07, recovery | agree |
| D5-020 | test | trade_policy, severity 3, S05 S06 S07, confirmation | agree |
