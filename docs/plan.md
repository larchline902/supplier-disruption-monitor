# Project plan

v2, 27 Oct 2026, after a four-lens review (assessor, engineering, group, minimal). Updated after each check-in.

**Status, 27 Oct 2026, evening.** By Fyodor's decision every build task that could be finished was finished, and the decisions that could not wait for the group were taken, each recorded in `PROGRESS.md`. The final test run (6a) was done early, on 27 Oct, after the prompt freeze; the test split is now closed. Done: everything with owner "build", plus drafts of 1f, 2e, 2f, 4f, 6b, 6d and 6e. Blocked: MiniLM index, LoRA (5d), the `final-eval` tag push. Open for people: `docs/blocked.md` section 5. The dates and tasks below are unchanged.

## Goal
On 16 Dec, show a working monitor that replays five real disruptions against Talgrat's supply base, raises the right alerts early, drafts cited mitigation notes for a human to approve, and reports measured precision, recall, warning time and cost. The story for the assessors: a well-chosen use case, every taught concept applied where it earns its place and measured, an evaluation set checked by an independent second pass before any tuning.

## Definitions
These are fixed so that every module, metric and slide means the same thing (also in `docs/decisions.md`, section 8).
- **Alert:** an item with `is_relevant = true`, severity 3 or more, and at least one linked supplier, site or lane ID. One alert per item. A mitigation note is drafted only for alerts.
- **Case:** alerts grouped by linked entity (supplier, site or lane). The first alert opens the case, later alerts update severity and stage (an alert on two open cases merges them), a recovery item (stage `recovery`) closes it when it covers all the case's open entities, otherwise the case stays open as partly recovered. The case store is the system's memory component.
- **Time to alert** (sudden disruptions D1, D2, D3): date of the first alert on the right entity minus `event_start_date`. Companion metric: whether the first-signal item was alerted with the right entity and severity within one.
- **Warning time** (slow disruptions D4, D5): `official_impact_date` minus the date of the first alert on the right entity.
- **False alarm:** an alert on a distractor item. Reported per 100 distractors and per disruption window.
- **Alerts per disruption:** number of alerts raised inside the window, target 1 to 3 cases.
- **Cost per item:** input and output tokens times the model price, split by model.
- **Dev and test:** dev = D1 (sudden, site) + D4 (slow, lane); test = D2 (sudden, lane) + D3 (sudden, site) + D5 (slow, commodity). Look-alike distractors go with the disruption they mimic; the rest split in half by ID. Prompts are tuned on dev only. The test split is run once, by Fyodor, on the named day; `replay.py` refuses it otherwise.

## Dates
| Date | What |
|---|---|
| Wed 4 Nov | L7 and L8 heard; L6 slides or recording summarised. Roles named in WhatsApp, repo invitations sent. |
| Thu 5 Nov | Coding credit expires. Corpus, draft labels, triage, replay and cache done. |
| Mon 9 Nov | Group call 1. Dev-split labels checked (second pass). |
| Tue 10 Nov | Everyone has run `uv sync && uv run pytest`. MOFCOM decision on the rare-earth suspension: run it through `run-item`. |
| Wed 11 Nov | Kickoff: brief, live run on one item, questions. Scope and rules learned. Plan updated that evening. |
| Wed 18 Nov | Check-in 1 (Elina presents): replay of D1 and D4, first dev metrics, labeller agreement. |
| Wed 25 Nov | Check-in 2 (Tomas): a cited mitigation note in the inbox, citation accuracy, retrieval table. |
| Mon 30 Nov | Group call 4: slide sections assigned. Test-split labels checked (second pass). |
| Wed 2 Dec | Check-in 3 (Fyodor): safety numbers, agentic follow-up gain, MCP run. Prompt freeze that evening. |
| Thu 3 Dec | Final run on the test split (Fyodor). Only bug fixes after this, never prompt changes; a bug fix means one rerun, recorded in PROGRESS. |
| Fri 4 Dec | Dry recording of the demo from the cache. |
| Mon 7 Dec | Video v1. Group call 5: LoRA and MCP in or out of the deck. |
| Wed 9 Dec | Check-in 4 (Tomas): dress rehearsal with the final slides. Code freeze. |
| Fri 11 Dec | Rehearsal 1, timed, all three. Sat 12 Dec: speaker notes complete. |
| Sun 13 Dec | Final video. Tue 15 Dec: rehearsal 2. |
| Wed 16 Dec | Presentation. |

Group call: Mondays 9, 16, 23, 30 Nov, 7 and 14 Dec, 45 minutes, fixed agenda: last week's human tasks done or not, who presents on Wednesday, decisions due.

## Phases
Each task names an output and an owner. "Build" means code written on a reviewed branch; Fyodor merges after the module's second reviewer approves.

### Phase 0, done (27 Oct)
Repo, decisions, company data v1.0, loader, linking, exposure rules and exposure agent (141 tests), verified timelines, corpus format, labelling guide.

### Phase 1, 28 Oct to 5 Nov: data, triage, replay
| # | Task | Output | Owner |
|---|---|---|---|
| 1a | Corpus of 150 to 190 items with real URLs (floor 15 per disruption and 30 distractors), draft labels by a model, dev/test split as defined above | `data/corpus/items.jsonl`, `splits.json`, `corpus.py` | build |
| 1b | Replay loop and model cache: `replay(items, step, cache)` is the only date-ordered loop; `ModelCache` keyed by model, instructions, output schema and input, stored in `data/cache/`, committed; flag `--cache replay, record, off`; `replay` fails loudly on a miss. Test-split guard. Done when a second dev run makes zero API calls and identical output | `replay.py`, `cache.py` | build |
| 1c | Triage on Haiku with structured output and `link_triage`; two instruction sets, a one-line prompt and the full prompt (role, format, few-shot examples from the labelling guide, negative rule on instructions in the text), both evaluated | `triage.py` | build |
| 1d | Triage evaluation on dev through the replay: relevance P/R/F1, event type, severity, linking P/R, time to alert, warning time, false alarms, cost and latency; metric definitions written down before the run | `eval/metrics.py`, `eval/README.md`, `eval/results/` | build |
| 1e | Document templates: one playbook, one dual-sourcing option sheet, one contract with force majeure and allocation clauses, each with frontmatter (`doc_id`, type, supplier or part family, effective date) and numbered clause IDs like `C-S01-FM-2`, 300 to 600 words | `data/docs/` (3 files) | build |
| 1f | L6 summary: slides or recording watched, one page naming the evaluation and safety patterns taught, mapped to tasks 3b, 4a, 4b, 5a | `docs/l6-summary.md` | agent lead |
| 1g | Roles named, repo invitations, second repo admin named | `docs/decisions.md` section 7 | Fyodor, all |

Concepts shown: L2 prompt specificity and few-shot (1c comparison), L4 evaluation set first (1d), L5 structured output.

### Phase 2, 6 to 11 Nov: pipeline to exposure, kickoff
| # | Task | Output | Owner |
|---|---|---|---|
| 2a | Pipeline: triage, link, exposure, case store (open, update, close by entity), writing `alerts.jsonl` (schema: alert_id, item_id, date, triage, linked IDs, exposure, case_id, note, sources, tool calls, model calls, cost) and a per-item log | `pipeline.py`, `cases.py` | build |
| 2b | `run-item`: a pasted URL, headline, date and summary becomes a corpus item and runs through the pipeline; the live item for 10 Nov and the fallback if a replay is not accepted | `sdm run-item` | build |
| 2c | Label check on dev: an independent Claude pass labels every item from the guide, blind to the drafts; agreement reported; disagreements settled by a third pass; spot check of the 20 most disputed items with Claude (Opus 5.5) by Fyodor's decision (done 28 Oct, `eval/spotcheck.md`). Students may verify later | `eval/agreement.md` | model passes; spot check Claude |
| 2d | Playbook and contract documents, 25 to 30 files from the templates, covering every supplier, with two outdated clause versions and two near-duplicate playbooks so retrieval has to discriminate | `data/docs/` | model-drafted, by 11 Nov; group may review |
| 2e | Kickoff pack: one-page brief; the three use cases from the 27 Oct vote scored 1 to 5 on business value, adoption and data readiness with one line of evidence each; architecture-to-lecture map; L7 and L8 vocabulary folded in; the four open questions ranked, each with our fallback; roles table with the presenter rotation | `docs/brief.md` | Fyodor, data lead for the scoring text |
| 2f | Demo script v0 from the Renesas run of 27 Oct and a sketch of the inbox screen | `docs/demo-script.md` | demo lead |

Check-in content for 11 Nov: a 3-minute live run on one D1 item and on the 10 Nov MOFCOM news.

### Phase 3, 12 to 18 Nov: retrieval, inbox, evaluation v1 (check-in 1)
| # | Task | Output | Owner |
|---|---|---|---|
| 3a | Retrieval: chunk by clause (separator-based, metadata doc_id, clause_id, supplier, part family), local embeddings behind an `Embedder` protocol (fastembed all-MiniLM-L6-v2, hash-based fake in tests), BM25, Reciprocal Rank Fusion, top-k with a threshold chosen on dev, numbered sources; index stored in `data/index/`, warm-up script | `retrieval.py` | build |
| 3b | Retrieval evaluation: 25 to 30 query-to-clause pairs; recall@5 and MRR for vector only, BM25 only and RRF | `eval/retrieval.md` | pairs: retrieval lead; run: build |
| 3c | Inbox, single Streamlit page: left, alert list by date with severity badge and entity; right, triage fields, exposure table (part, product, cover days, days short, CHF at risk), note options, sources with clause ID and text, buttons Approve, Edit, Reject writing to `data/decisions.jsonl`, expandable trace of model and tool calls. Reads `alerts.jsonl` from the cache | `app/` | build; feedback demo lead |
| 3d | Evaluation v1 on dev through the replay: all metrics in Definitions, alerts per disruption, budget trips, cost per item by model | `eval/results/dev_v1.md` | build |
| 3e | Check-in 1: data lead shows the D1 and D4 replay in the inbox, triage F1 and labeller agreement; asks whether the replayed corpus is acceptable if the kickoff did not settle it | | data lead |

### Phase 4, 19 to 25 Nov: mitigation notes, quality, ablation (check-in 2)
| # | Task | Output | Owner |
|---|---|---|---|
| 4a | Mitigation note on Sonnet: structured note (options: alternative supplier, safety stock, allocation; cited clauses; confidence), grounded prompt as in L3 (answer from sources only, cite, admit gaps); notes drafted for alerts only | `mitigation.py` | build |
| 4b | Citation check: automatic (every citation resolves to an existing clause ID and the quoted text matches) plus a human sample of 20 | `eval/citations.md` | build; sample: retrieval lead |
| 4c | Note rubric: three criteria (grounded in the cited clauses, options match the exposure table, nothing outside policy) agreed at the Monday call; 20 dev notes rated blind by two raters (done 28 Oct by two Claude raters by Fyodor's decision, `eval/ratings.md`); LLM judge on Sonnet and on Haiku; inter-rater and judge-to-human agreement reported; single-vendor bias stated on the limitations slide | `eval/rubric.md`, ratings CSV | raters: two Claude raters |
| 4d | Ablation, two tables from the cache. Triage rungs: zero-shot prompt, full prompt with few-shot, full prompt plus company facts, scored on relevance F1, severity within one, linking F1. Note rungs: Sonnet without retrieval vs with hybrid retrieval, scored on citation validity and the rubric | `eval/ablation.md` | build |
| 4e | Prompt tuning on dev only; changelog naming the technique behind each change and the metric delta | `docs/prompt-changelog.md` | build |
| 4f | Slide skeleton (titles only, from the storyline) and demo script v1 | `docs/slides-outline.md` | demo lead |
| 4g | Check-in 2: retrieval lead shows a cited note in the inbox, citation accuracy and the retrieval table; asks which evaluation the lecturers want to see most | | retrieval lead |

### Phase 5, 26 Nov to 2 Dec: safety, agentic step, MCP (check-in 3)
| # | Task | Output | Owner |
|---|---|---|---|
| 5a | Adversarial set, outside the splits: about 10 items with an `expect` block each: injected instructions in headline, summary and in one tool result; a fictional supplier; a contradictory pair (expected: confidence low, both facts quoted); a look-alike name. `run_safety.py` asserts each expectation from recorded outputs; result reported as N changed of N | `data/corpus/adversarial.jsonl`, `eval/safety.md` | items: agent lead; code: build |
| 5b | Agentic follow-up: when triage confidence is low or linking is ambiguous, the agent may call `related_items(entity_id, days_back=7)` (only items dated on or before the replay date, never the test split while on dev) inside `request_limit=4`; time to alert and false alarms with and without it, from the shared cache | `agent.py`, `eval/agentic.md` | build |
| 5c | MCP: a stdio server over the four existing tools (official SDK), the agent consuming it through pydantic-ai's MCP client behind a flag; a replay of D1 in-process and over MCP must give identical `alerts.jsonl`; one injection test through an MCP tool result. One-day box | `mcp_server.py` | build; review agent lead |
| 5d | Fine-tuning rung: LoRA on SmolLM2-135M from the course lab repo as a relevance and event-type classifier trained on verified dev labels; evaluated once on test inside 6a as an extra column. Half-day box; first to cut if behind | `eval/lora.md` | build |
| 5e | Label check on test, same method as 2c (spot check done 28 Oct, after the final run, no test label changed) | `eval/agreement.md` | model passes; spot check Claude |
| 5f | Keyless demo command: `uv run sdm demo` replays D1 and D4 from the committed cache with no API key; verified on another member's laptop | | demo lead |
| 5g | Check-in 3: agent lead shows the safety numbers, the follow-up gain and the MCP run; asks about presentation and video length if still unknown | | agent lead |

Cut order if behind: 5d LoRA, then the measurement in 5b (keep the follow-up), then the LLM judge in 4c (keep the ratings). MCP stays.

### Phase 6, 3 to 9 Dec: final run, deck, video (check-in 4)
| # | Task | Output | Owner |
|---|---|---|---|
| 6a | Final run on the test split, 3 Dec, with the LoRA column if 5d is done; committed cache; commit tagged `final-eval` | `eval/results/test_final.md` | Fyodor |
| 6b | Business value: per disruption, warning days times revenue per day at risk, against the cost of the alerts in API spend and analyst minutes | `eval/value.md` | Fyodor |
| 6c | README, final architecture doc with the concept matrix, limitations and next steps | `README.md`, `docs/architecture.md` | build, reviewed by all |
| 6d | Deck along the storyline, figures from the results, one section per presenter, speaker notes | `docs/slides/` | all, see the map below |
| 6e | Demo video from the cache, 3 to 4 minutes unless the rules say otherwise: D4 early signal of 19 Nov 2023, carrier pause of 15 Dec, cited note, approve; a distractor that stays quiet; the 10 Nov live item. Dry run 4 Dec, v1 7 Dec | `docs/demo-script.md`, video | demo lead |
| 6f | Check-in 4 as dress rehearsal with the final slides | | demo lead |

### Phase 7, 10 to 16 Dec
Rehearsals 11 and 15 Dec, speaker notes by 12 Dec, final video 13 Dec, no code changes.

## Presentation storyline and who speaks
1. Hook (Fyodor): one number from our own system, for example how much revenue a single fab fire put at risk and how many weeks before European lines stopped the monitor flagged the rare-earth controls.
2. Use case and discovery (Elina): Talgrat, what the supply chain team does by hand, the three ideas scored, why this one won; L7 and L8 vocabulary.
3. Demo, 90 seconds (Tomas).
4. Architecture (Tomas: retrieval and citations, tools, MCP, budgets, patterns): one diagram with lecture numbers on the boxes, workflow first and agentic where measured to help.
5. Evaluation (Fyodor): labels checked by an independent second pass and spot-checked by hand, the two ablation tables as the climax, warning time per disruption, false alarms, cost per item; where we stopped on the adaptation ladder and why.
6. Safety (Tomas): N of N injections resisted, approval gate, audit trail, budget trips.
7. Limitations and adoption (Elina, who also presents the value slide in part 5): static supply base, summaries not full texts, single-vendor judge, what a company needs to deploy it.

## Concept matrix
| Concept | Task | Evidence | Slide |
|---|---|---|---|
| L1 taxonomy, workflow vs agent | 2a, 5b | fixed pipeline; follow-up gain measured | 4 |
| L1 memory | 2a | case store | 4 |
| L2 prompting | 1c, 4e | one-line vs full prompt table; changelog | 5 |
| L3 chunking, embeddings, hybrid, citations | 3a, 3b, 4b | retrieval table; citation accuracy | 4, 5 |
| L4 eval first, ladder, unseen test | 1d, 2c, 4d, 5d, 6a | agreement; ablations; test run | 5 |
| L5 structured output, tools, budget | 1c, 2a, 3d | Pydantic outputs; tool log; budget trips | 4, 6 |
| L5 MCP | 5c | identical alerts over MCP; injection via tool result | 4, 6 |
| L6 patterns, evals, safety | 1f, 4c, 5a | pattern map; judge agreement; safety numbers | 4, 6 |
| L7, L8 value and adoption | 2e, 6b | scoring table; value per disruption | 2, 7 |

## Who does what
| Role | Owner | Work and second review |
|---|---|---|
| Product and evaluation lead | Fyodor Batchkala | plan, decisions, merges, evaluation design, final run, robustness checks, check-in 3; deck slides 1, 2, 9 to 11 and 16 |
| Data and use-case lead (the plan's data lead) | Elina Teplygina | a person's check of 20 test labels, scoring text, value and adoption story, check-in 1; deck slides 3, 4, 12, 14 and 15; reviews `corpus.py` |
| System and demo lead (the plan's retrieval, agent and demo leads) | Tomas Pinto Ferreira Dias | citation sample of 20, L6 summary check, keyless demo on his laptop, demo, video voice-over, check-ins 2 and 4; deck slides 5 to 8 and 13; reviews `retrieval.py`, `mitigation.py`, `agent.py`, `mcp_server.py`, `app/` |

Three people since 28 Oct 2026 (five before). Backups: Fyodor for Elina, Elina for Tomas, Tomas for Fyodor. Where a task below names the data lead, read Elina; the retrieval, agent or demo lead, read Tomas.

Rules: every human task has a backup and is sized at three hours or less; a task not delivered 48 hours before its check-in is done by the backup and PROGRESS records who did it. Human tasks are mirrored as GitHub issues with assignee and date once roles are named.

## Offline and online
Tests run offline with mocked models and a fake embedder. Online checks, each once and cached: triage on dev (cost cap USD 2 per run), 20 rated notes, the adversarial run, one MCP run with the real model, the embedding warm-up. Every demo, ablation and video reads from the cache.

## Costs
Haiku for volume, Sonnet for notes and judging. Whole project under USD 30 of the USD 100 API credit.

## Risks
| Risk | Response |
|---|---|
| Corpus items with wrong dates or dead links | validator, reviewed sample, sources table in `data/ground_truth/` |
| Labels drafted by a model | independent blind second pass, third pass on disagreements, hand spot check of 20 items, stated on the limitations slide; students verify if time allows |
| Kickoff changes the scope or rules | plan updated on 11 Nov; `run-item` is the fallback for a rejected replay |
| L6 not yet seen | 1f by 4 Nov from slides or recording; otherwise ask at the kickoff |
| Demo fails live | keyless demo from the cache, verified on a second laptop; video recorded early |
| One person holds everything | second reviewer per module, second repo admin, presenter rotation, backups |
| Behind schedule | cut order above |

## Open until the kickoff
Submission format, presentation and video length, grading rubric, whether a replayed corpus is acceptable, real supplier names in a fictional supply base. The use-case vote (5 of 5, 27 Oct) is recorded in `docs/brief.md`.
