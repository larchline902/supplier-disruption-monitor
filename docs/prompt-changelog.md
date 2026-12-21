# Prompt changelog (plan 4e)

Tuning on dev (D1, D4 and their distractors, 77 scored items, labels `checked`) plus one adversarial item, AD-007, which the v2.1 rule was written for. The test split was not used; it ran once afterwards with the frozen prompts (`eval/results/test_final.md`). Every change comes from reading the dev errors of the run before it. The three v2.0 changes restate rules and worked examples of `docs/labelling-guide.md` and the checked labels; the v2.1 change restates what plan task 5a expects. So no change is fitted to single items. Numbers are triage and linking on dev (`eval/run_triage_eval.py`), from the committed cache: v1 in `eval/results/triage_full_v1_claude-haiku-5-5_2026-10-27.json`, v2.1 in `eval/results/triage_full_claude-haiku-5-5_2026-10-27-v2.json`.

## v1 (27 Oct): the full prompt as first built
Role, audience, output format, event types, severity scale with rules, company context from `data/company/`, look-alike names, three worked examples, the untrusted-data rule. Kept as `full_v1` in `src/sdm/triage.py` so the comparison can be replayed.

Dev errors that crossed the alert threshold: the carrier suspensions of the Red Sea (D4-003, D4-004, D4-007, D4-014) and the Tesla Grünheide pause (D4-009) were rated 2 where the labels say 3, so D4 raised no alert at all. Market items that report the Red Sea diversions (D4-006 freight index, D4-013 Maersk outlook, D4-024) were marked not relevant.

## v2.0: lane severity and market news
| Change | Technique (course L2) | Why |
|---|---|---|
| A major carrier suspending Red Sea, Bab al-Mandab or Suez transits with no end date counts as a delay beyond four weeks: severity 3, stage confirmation. | Specific instruction that resolves a conflict between a general rule and a worked example | The prompt said "ships waiting or rerouting is 2" while its own worked example (Maersk pause) is 3. The labelling guide labels a carrier-wide suspension 3. Haiku followed the general rule. |
| A car or machine maker pausing a European plant because shipments on the route are late is 3, stage impact. | Specific instruction, with the signal stage named | The impact stage was recognised but rated like a reroute. |
| Market news (freight rates, carrier outlooks, canal revenues) is relevant with severity 1 or 2 when it reports a disruption on one of our lanes. | Positive rule next to the existing negative one ("not market commentary") | The negative rule was read as "all market news is irrelevant". The guide labels such items relevant (worked example: Toyota shares fall after the Renesas fire). |

## v2.1: contradictions (the frozen prompt, `full`)
| Change | Technique | Why |
|---|---|---|
| When the item reports claims that contradict each other or an earlier official statement, set confidence low and name both claims in the rationale. | "Ask, don't invent": flag uncertainty instead of choosing one side | Plan 5a expects low confidence on the contradictory pair (AD-007); v1 gave medium and took the unofficial claim. |

## Effect on dev (triage and linking)
| Prompt | Relevance F1 | Event type | Severity within one | Linking F1 | False alarms per 100 distractors | Warning time D4 | Alerts on D4 items |
|---|---|---|---|---|---|---|---|
| v1 (`full_v1`) | 0.94 | 93% | 93% | 0.91 | 0.0 | no alert | 0 |
| v2.0 | 0.95 | n/a | 96% | 0.92 | 4.2 | -1 day | 4 |
| v2.1 (`full`) | 0.96 | 98% | 96% | 0.93 | 0.0 | -1 day | 4 |

v2.0 was an intermediate prompt: it is not kept in `src/sdm/triage.py` and no result file is committed for it, so its row cannot be replayed. v2.0 raised one false alarm (DX-020, a Fukushima earthquake update on the Naka fab whose label is relevant, severity 2, filed as a distractor); v2.1 did not. The first D4 alert is D4-003 (MSC and CMA CGM suspend transits, 16 Dec 2023), one day after the official impact date. Warning time -1 day is the best possible on the scored dev items: the official impact item itself, the Maersk pause of 15 Dec, is a few-shot example and is left out of scoring.

The whole pipeline with v2.1 (exposure, notes, cases) is in `eval/results/dev_v2.md`; v1 stays reproducible as `eval/results/dev_v1.md` (`uv run python eval/run_dev.py --version v1 --cache replay`).

## Prompt freeze
v2.1 was frozen before the test run. After the freeze, only bug fixes are allowed, never prompt changes (plan, 3 Dec rule).
