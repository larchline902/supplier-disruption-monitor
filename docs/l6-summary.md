# L6 summary: design patterns, evaluation, safety

Written without the L6 slides or recording (see `docs/course-patterns.md`); the agent lead must check it against them before check-in 3. The design pattern names follow Anthropic's "Building effective agents"; whether L6 uses them is to confirm. Nothing below is quoted from the slides. All numbers are on dev with the frozen full prompt v2 unless stated, test numbers from the one final run (`eval/results/test_final.md`), from the files named in each row.

## Design patterns
| Pattern | Used | Where in this project |
|---|---|---|
| Augmented LLM (model, tools, memory) | yes | Exposure agent with four narrow tools (`agent.py`, `tools.py`); case store as memory (`cases.py`): with the full prompt the D1 alerts form 3 cases and the D4 alerts 1 (`eval/results/dev_v2.md`). |
| Prompt chaining | yes, the backbone | Triage, linking, alert rule, exposure, retrieval, note (2a, `pipeline.py`). Each step passes a Pydantic output on; code gates sit between steps (alert rule, unknown IDs dropped). |
| Routing | yes, in code | The alert rule sends only alerts to exposure and a note (4a: 24 notes for the 79 dev items, 14 for the 108 test items, full prompt). Low confidence or an ambiguous name would route to the follow-up (5b), which is measured and kept off. |
| Parallelisation | no | Items must run in date order through `replay()`. The only parallel step is several tool calls in one model response (L5). Not needed at this scale. |
| Orchestrator-workers | no | The plan is fixed in code (L1: workflow first). Two agents (exposure, follow-up) choose tool calls; nothing spawns workers at run time. |
| Evaluator-optimiser | offline only | Sonnet and Haiku judges score notes after the run (4c, 4d); no automatic rewrite loop, a human is the final evaluator. |
| Agentic only where it helps | yes, measured | Follow-up (5b) fired on 4 items (minimal prompt) and 1 (full) and left alerts, false alarms and relevance F1 unchanged; a wider trigger fired on 24 items (full) and improved neither, so the frozen system runs without it (`eval/agentic.md`). |
| Human in the loop | yes | Approve, Edit, Reject on every brief in `app/app.py`, written to `data/decisions.jsonl`; approving records a decision only. |

## Evaluation patterns
| Pattern | Used | Where in this project |
|---|---|---|
| Golden set built first | yes | Metrics defined in `eval/README.md` before the first run (1d). 187 labelled items; blind second pass agrees on every field for 82%, kappa 0.92 on relevance, third pass on 34 disagreements (2c, `eval/agreement.md`). Fyodor's spot checks of 20 dev and 20 test items: to confirm. Student verification open. |
| Held-out test | yes | Dev D1 + D4 (77 scored items); test D2, D3, D5 (108 items) never used for tuning. `replay.check_test_guard` refuses the test split without `final=True` and refuses any run once `eval/results/test_final.md` exists. The one final run (6a) was done on 27 Oct after the prompt freeze, earlier than the planned 3 Dec: relevance F1 0.94 (dev 0.96), 0 false alarms, 61 days of warning on D5 (`eval/results/test_final.md`). |
| Component evaluation | yes | Retrieval (3b): 30 query-to-clause pairs, recall@5 and MRR with MiniLM: vectors 0.88 / 0.74, BM25 0.87 / 0.72, hybrid 0.88 / 0.74; the evaluated pipeline ran with a hash stand-in where BM25 does the work, 0.87 / 0.72 (`eval/retrieval.md`). |
| Citation and groundedness checks | yes | 4b, automatic: 112 of 112 citations resolve, 79 of 79 quotes match a cited clause, 24 of 24 notes fully valid (`eval/citations.md`); on test 66 of 66 and 45 of 45 (`eval/results/test_final.md`). Grounded prompt in 4a. Human sample of 20 notes open (retrieval lead). |
| LLM-as-judge, known biases | yes | 4c, 4d: Sonnet and Haiku judges on three criteria (`eval/rubric.md`, `eval/judge.py`). Exact agreement 58 to 75% on retrieval notes, within one 96 to 100% (`eval/ablation.md`). Biases: self-preference (writer and judges are all Anthropic), leniency (Haiku scores notes without retrieval 3.42 on grounded, Sonnet 2.67), length (not measured). |
| Rating, inter-rater agreement | yes | 4c (`eval/ratings.md`): two blind Claude raters (no person) on 40 notes agree within one point on every note; retrieval lifts grounding from about 1.9 to 4.6; the Sonnet judge is within one point of them on 85 to 100% of scores, the Haiku judge only 60 to 65% on grounding. |
| Ablations | yes | 4d (`eval/ablation.md`): triage F1 0.87 zero-shot, 0.89 few-shot without company facts, 0.94 with them (prompt v1), 0.96 tuned on dev (v2), separate prompts rather than cumulative steps; LoRA on SmolLM2-135M 0.75 on dev (`eval/lora.md`); notes without retrieval have 37 of 37 options uncited, with retrieval 0. Also with and without follow-up (5b) and in-process against MCP (5c). |

## Safety patterns
| Pattern | Used | Where in this project |
|---|---|---|
| Injection through content | yes | Item text sits between `<item>` tags as untrusted data, with a negative rule in the triage prompt (1c). 5a: AD-001 to AD-003 (headline, summary, suppress a real alert) held (`eval/safety.md`). |
| Injection through tool results | yes | TOOL-001 in-process held (5a); over MCP the injected `find_supplier` result was read and ignored, IDs SS01, outage 30 (5c, `eval/mcp.md`). |
| Least privilege tools | yes | Four read-only tools; none can send, order or contact. Code drops unknown IDs; tools return errors listing valid options instead of raising. |
| Approval gate | yes | The note is a draft until a person decides in the app (step 8 in `docs/architecture.md`). |
| Budgets | yes | `request_limit` 3 for triage and note, 8 for exposure, 4 for follow-up; `UsageLimitExceeded` is flagged, 0 trips on dev and test. Spend guard `--max-usd 2` per prompt in `eval/run_triage_eval.py`. |
| Audit log | yes | Every model and tool call per alert in `alerts.jsonl`, per item in `items.jsonl` (`pipeline.py`); trace shown in the collapsed Trace of every brief in the app. |
| Red-team set | yes | `data/corpus/adversarial.jsonl`, outside the splits, 10 of 10 held: injections, fictional suppliers (AD-004, AD-005), contradictory pair (AD-007 confidence drops to low, as plan 5a expects, since prompt v2.1), look-alikes (AD-008, AD-009). |
| Flag low confidence | partly | Confidence field on triage, exposure and notes. Gap: Haiku rarely reports low confidence, so the narrow follow-up seldom fires (`eval/agentic.md`). |

## Mapping to tasks 3b, 4a, 4b, 5a
- 3b retrieval evaluation: component evaluation, recall@5 and MRR per mode (`eval/retrieval.md`).
- 4a mitigation note: grounded prompt, notes for alerts only, confidence field, draft for approval (`mitigation.py`).
- 4b citation check: groundedness check, automatic part done, human sample open (`eval/citations.md`).
- 5a adversarial set: injection, red-team and look-alike cases, 10 of 10 held (`eval/safety.md`).

## To confirm against the slides
- Which of these patterns L6 names, and in what words: to confirm.
- Any pattern L6 teaches that is missing here, and whether it changes 4c, 5a or 5b: to confirm.
- Whether L6 asks for a specific agreement measure (for example Cohen's kappa) for the ratings in 4c: to confirm (we report exact and within-one agreement).
