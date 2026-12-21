# Triage results on dev

Latest run per prompt and model, from the JSON files in this folder, triage and linking only (the whole pipeline is in `dev_v1.md` and `dev_v2.md`). Labels are `checked` by an independent second pass, not yet verified by students. `full` is prompt v2, `full_v1` the prompt before tuning (`docs/prompt-changelog.md`). Definitions: `eval/README.md`.

| Prompt | Model | Date | Items | Relevance F1 | Event type acc. | Severity within one | Linking F1 | False alarms per 100 distractors | Time to alert D1 (days) | Warning time D4 (days) | Tokens per item | USD per item |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| full | claude-haiku-5-5 | 2026-10-27-v2 | 77 | 0.96 | 98% | 96% | 0.93 | 0.0 | 0 | -1 | 6162 | 0.00088 |
| full_v1 | claude-haiku-5-5 | 2026-10-27 | 77 | 0.94 | 93% | 93% | 0.91 | 0.0 | 0 | n/a | 5933 | 0.00084 |
| minimal | claude-haiku-5-5 | 2026-10-27 | 77 | 0.87 | 96% | 93% | 0.91 | 16.7 | 0 | -1 | 2078 | 0.00044 |
