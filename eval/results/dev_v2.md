# Evaluation v2 on dev

Dev split, 77 scored items (D1, D4 and their distractors; few-shot items D1-002, D4-002 left out of the scores but run, so they can open cases), labels `checked`. The whole pipeline ran once per triage prompt, the one-line prompt and the full prompt v2, tuned on dev (`docs/prompt-changelog.md`), with real models through the cache: Haiku 5.5 for triage and the exposure agent, Sonnet 5.5 for notes (alerts only). Retrieval used hybrid search with the HashEmbedder, with the relevance threshold chosen in `eval/retrieval.md`, the setup the build environment allowed; MiniLM was measured later and adds little on this corpus (`eval/retrieval.md`). Definitions: `eval/README.md` and `docs/decisions.md` section 8.

| Metric | minimal | full |
|---|---|---|
| Relevance precision | 0.79 | 0.95 |
| Relevance recall | 0.96 | 0.98 |
| Relevance F1 | 0.87 | 0.96 |
| Event type accuracy (relevant items) | 96% | 98% |
| Severity exact | 67% | 75% |
| Severity within one | 93% | 96% |
| Linking F1, all IDs | 0.91 | 0.93 |
| Linking precision / recall | 0.89 / 0.93 | 0.94 / 0.93 |
| Time to alert D1 (days) | 0 | 0 |
| D1 first signal alerted right | yes | yes |
| Warning time D4 (days) | -1 | -1 |
| Alerts on D1 items | 23 | 18 |
| Alerts on D4 items | 8 | 4 |
| Cases opened per disruption | D1 7, D4 2, distractor 4 | D1 3, D4 1 |
| False alarms (alerts on distractors) | 4 | 0 |
| False alarms per 100 distractors | 16.7 | 0.0 |
| False alarms in D1 / D4 window | 1 / 1 | 0 / 0 |
| Budget trips | 0 | 0 |
| Notes drafted | 36 | 24 |
| Citations resolving / quotes matching | 177 of 177 / 115 of 115 | 112 of 112 / 79 of 79 |
| USD per item, claude-haiku-5-5 | 0.00102 | 0.00126 |
| USD per item, claude-sonnet-5-5 | 0.00746 | 0.00528 |
| USD per item, all models | 0.00848 | 0.00653 |
| Tokens per item | 8125 | 10111 |
| Model latency per item (s) | 10.9 | 9.0 |

False-alarm items: minimal DX-001, DX-015, DX-020, DX-055; full none.

Rescored on 28 Oct 2026 from the recorded outputs after the label spot check (`eval/spotcheck.md`): severity exact 0.78 to 0.75; no model calls, nothing else changed.
