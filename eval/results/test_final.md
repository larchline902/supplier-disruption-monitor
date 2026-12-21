# Final run on the test split (plan 6a)

Test split, 108 items (D2 Suez blockage, D3 Texas winter storm, D5 rare-earth export controls, their look-alikes and half the other distractors), labels `checked`. Run once with the frozen prompts (`docs/prompt-changelog.md`); nothing was tuned on these items. Haiku 5.5 for triage and the exposure agent, Sonnet 5.5 for notes. `full` is the system as built (prompt v2, whole pipeline); `minimal` is the one-line prompt baseline, triage and linking only. Definitions: `eval/README.md`. The dev column repeats `eval/results/dev_v2.md` (full prompt) for comparison.

| Metric | minimal (test) | full (test) | full (dev) |
|---|---|---|---|
| Relevance precision | 0.67 | 0.89 | 0.95 |
| Relevance recall | 1.00 | 1.00 | 0.98 |
| Relevance F1 | 0.80 | 0.94 | 0.96 |
| Event type accuracy (relevant items) | 98% | 97% | 98% |
| Severity exact | 47% | 62% | 75% |
| Severity within one | 97% | 95% | 96% |
| Linking F1, all IDs | 0.80 | 0.91 | 0.93 |
| Time to alert D2, Suez (days) | 0 | 0 | n/a |
| Time to alert D3, Texas storm (days) | 2 | 2 | n/a |
| Warning time D5, rare earths (days) | 61 | 61 | n/a |
| Time to alert D1 (dev, days) | n/a | n/a | 0 |
| Warning time D4 (dev, days) | n/a | n/a | -1 |
| Alerts on D2 items | 19 | 2 | n/a |
| Alerts on D3 items | 11 | 8 | n/a |
| Alerts on D5 items | 11 | 4 | n/a |
| False alarms (alerts on distractors) | 5 | 0 | 0 |
| False alarms per 100 distractors | 12.2 | 0.0 | 0.0 |
| USD per item, all models | 0.00043 | 0.00357 | 0.00653 |

Full pipeline on test: 14 alerts, cases opened per disruption D2 2, D3 3, D5 2, budget trips 0, notes 14, citations resolving 66 of 66, quotes matching 45 of 45.

False-alarm items: minimal DX-004, DX-005, DX-006, DX-008, DX-009; full none.
First alert on the right entity, minimal: D2 D2-001 (2021-03-23); D3 D3-002 (2021-02-17); D5 D5-001 (2025-04-04).
First alert on the right entity, full: D2 D2-001 (2021-03-23); D3 D3-002 (2021-02-17); D5 D5-001 (2025-04-04).
