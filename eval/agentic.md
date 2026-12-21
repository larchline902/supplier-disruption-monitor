# Agentic follow-up on dev (plan 5b)

When triage is unsure, an agent may call `related_items(entity_id, days_back=7)` (earlier items of this replay only, never later ones, never another split) inside `request_limit=4`, then revises relevance, severity and confidence. Two triggers: narrow (low confidence or an ambiguous company name) and wide (also medium confidence at severity 2 or 3, the items next to the alert threshold). Everything else is the evaluation v2 pipeline (`eval/results/dev_v2.md`); all runs come from the shared cache.

| Prompt | Follow-up | Fired | Time to alert D1 | Warning time D4 | Alerts D1 / D4 | False alarms (per 100) | Relevance F1 | USD per item |
|---|---|---|---|---|---|---|---|---|
| minimal | without | 0 | 0 | -1 | 23 / 8 | 4 (16.7) | 0.87 | 0.00848 |
| minimal | narrow | 4 | 0 | -1 | 23 / 8 | 4 (16.7) | 0.87 | 0.00851 |
| minimal | wide | 50 | 0 | -1 | 22 / 10 | 4 (16.7) | 0.87 | 0.00884 |
| full | without | 0 | 0 | -1 | 18 / 4 | 0 (0.0) | 0.96 | 0.00653 |
| full | narrow | 1 | 0 | -1 | 18 / 4 | 0 (0.0) | 0.96 | 0.00653 |
| full | wide | 24 | 0 | -1 | 18 / 8 | 0 (0.0) | 0.95 | 0.00728 |

With the full prompt the follow-up fired on 1 item (narrow), 24 items (wide) and did not improve relevance F1 or false alarms, so the frozen system runs without it (plan 5b keeps the step, the measurement decides whether it is on). The gain is measured, not assumed, and reported as is.
