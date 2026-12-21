# Evaluation v1 on dev

Dev split, 77 scored items (D1, D4 and their distractors; few-shot items D1-002, D4-002 left out of the scores but run, so they can open cases), labels `checked`. The whole pipeline ran once per triage prompt, the one-line prompt and the full prompt v1, with real models through the cache: Haiku 5.5 for triage and the exposure agent, Sonnet 5.5 for notes (alerts only). Retrieval used hybrid search with the HashEmbedder, without a relevance threshold, the setup the build environment allowed; MiniLM was measured later and adds little on this corpus (`eval/retrieval.md`). Definitions: `eval/README.md` and `docs/decisions.md` section 8.

| Metric | minimal | full |
|---|---|---|
| Relevance precision | 0.79 | 0.94 |
| Relevance recall | 0.96 | 0.93 |
| Relevance F1 | 0.87 | 0.94 |
| Event type accuracy (relevant items) | 96% | 93% |
| Severity exact | 67% | 67% |
| Severity within one | 93% | 93% |
| Linking F1, all IDs | 0.91 | 0.91 |
| Linking precision / recall | 0.89 / 0.93 | 0.95 / 0.87 |
| Time to alert D1 (days) | 0 | 0 |
| D1 first signal alerted right | yes | yes |
| Warning time D4 (days) | -1 | n/a |
| Alerts on D1 items | 23 | 16 |
| Alerts on D4 items | 8 | 0 |
| Cases opened per disruption | D1 7, D4 2, distractor 4 | D1 1 |
| False alarms (alerts on distractors) | 4 | 0 |
| False alarms per 100 distractors | 16.7 | 0.0 |
| False alarms in D1 / D4 window | 1 / 1 | 0 / 0 |
| Budget trips | 0 | 0 |
| Notes drafted | 36 | 17 |
| Citations resolving / quotes matching | 154 of 154 / 112 of 112 | 73 of 73 / 49 of 50 |
| USD per item, claude-haiku-5-5 | 0.00102 | 0.00109 |
| USD per item, claude-sonnet-5-5 | 0.00769 | 0.00364 |
| USD per item, all models | 0.00871 | 0.00473 |
| Tokens per item | 8139 | 8637 |
| Model latency per item (s) | 11.0 | 7.4 |

False-alarm items: minimal DX-001, DX-015, DX-020, DX-055; full none.
