# Architecture

## Pipeline
For each news item, in date order (a replay of past news, not a live feed), through `replay()` and the model cache:

1. **Triage** (`triage.py`, Haiku 5.5). Structured output: relevant or not, event type, severity 1 to 5, companies, locations, commodities, signal stage, confidence, rationale. The item text is untrusted data inside delimiters.
2. **Linking** (`link_triage`, deterministic). Names and places to supplier, site and lane IDs with `linking.py`; lane keywords give L1 and L2; the labelling guide's commodity rule links Chinese magnet makers for rare-earth controls.
3. **Follow-up** (`followup.py`, optional, agentic, off in the frozen system). When triage confidence is low or a name is ambiguous, an agent may call `related_items` on earlier items of the replay, within `request_limit=4`. Measured on dev, it did not improve the metrics (`eval/agentic.md`).
4. **Alert.** Relevant, severity 3 or more, at least one linked ID (decisions.md section 8). Alerts open or update a case by entity; an alert on two open cases merges them into the oldest. A recovery item closes a case when it covers all of the case's open entities; otherwise it takes those entities out and the case stays open (`cases.py`, the memory component).
5. **Exposure** (`agent.py`, Haiku 5.5 with tools, agentic). The agent picks supplier, site and lane IDs and the outage with `find_supplier`, `find_sites`, `list_lanes`, `get_exposure` inside a request budget; code drops unknown IDs and computes cover, gap days and revenue at risk with `exposure.py`. The tools also run over MCP (`mcp_server.py`, pipeline flag `--mcp`).
6. **Retrieval** (`retrieval.py`). Clause chunks of 34 documents, embeddings plus hand-written BM25 merged with Reciprocal Rank Fusion, a relevance threshold on the vector ranker chosen in `eval/retrieval.md`, supplier filter, superseded clauses last, numbered sources.
7. **Mitigation note** (`mitigation.py`, Sonnet 5.5, alerts only). Grounded prompt: sources first, answer from them only, cite [n], name gaps. Code maps [n] to clause IDs.
8. **Human approval** (`app/app.py`). A person approves, edits or rejects each brief; the decision goes to `data/decisions.jsonl` (or `SDM_DECISIONS_PATH`). The app also lists the items that raised no alert. Nothing is sent or ordered by the system.

The workflow is fixed in code; the model chooses only in step 5 (tool calls) and step 3 (whether to look up related items). Every model call goes through `cache.py`, so evaluations, the app and the demo replay with zero API calls.

## App
`app/app.py` is the surface for a person (docs/ux-plan.md). Screens: Home (what it is, tiles, the five stories, the Renesas key brief inline), Story (timeline, date slider, the chosen warning's brief), Brief (one warning: headline, what happened, what we buy, how long our stock lasts, what to do with the clauses it rests on, the gaps, the decision, then the collapsed "Why it thinks so" and "Trace"), Quiet (what it kept quiet, and the attacks it ignored) and Run it on new news (needs a key; says so without one).
- The link is the state: `/`, `/story?story=D1`, `/brief?story=D1&alert=ALERT-0014`, `/quiet?story=D1`, `/run`. Every page falls back to Home when a parameter is missing or wrong.
- Keyless: pages read committed runs, evaluation files, company data and ground truth through `inbox.py`; no page imports `agent.py`, `pipeline.py` or `demo.py`, and nothing on screen is computed by a model. `/run` calls `sdm run-item` in a subprocess when a key is set.
- Plain words: `words.py` maps every code to a name and every value to words; `brief.py` builds the brief as data with pure, tested functions. Codes stay inside the collapsed sections.
- `scripts/capture_app.js` takes every screen at 1440 and 1024 wide into `docs/img/app/` and fails on overflow or a code on the surface.

## Modules
```
src/sdm/
  company.py     typed loader for data/company/*.csv
  linking.py     match names and places to suppliers and sites
  exposure.py    exposure rules v0: BOM walk, inventory cover, revenue at risk
  tools.py       thin tool wrappers that return text or errors listing valid options
  agent.py       exposure agent with a request budget, in-process or over MCP
  mcp_server.py  the four tools over stdio (official mcp SDK)
  corpus.py      news items, labels, validator, dev/test split
  cache.py       model cache keyed by model, instructions, output schema and input
  replay.py      the only date-ordered loop, with the test-split guard
  triage.py      triage (four prompt variants: minimal, fewshot, full, full_v1) and link_triage
  followup.py    agentic follow-up with related_items
  cases.py       case store
  retrieval.py   documents, chunks, embedders, BM25, RRF, sources and citations
  mitigation.py  grounded mitigation note
  pipeline.py    the workflow, writing alerts.jsonl, items.jsonl, results.jsonl, cases.json
  costs.py       model prices
  paths.py       repository paths
  inbox.py       loaders for the app: stories, items, decisions, tiles, attacks
  words.py       the plain word for every code and value the app shows
  brief.py       a warning as a plain-language brief (pure functions, no Streamlit)
  cli.py, demo.py  sdm run-item and sdm demo
app/app.py       the Streamlit app: navigation, header, footer (the old entry point is a stub that runs it)
app/ui.py, app/render.py, app/timeline.py, app/views/  shared pieces, the brief renderer, the timeline, the five screens
eval/            metric definitions, runners and results (see eval/README.md)
scripts/         build_index.py, check_links.py, capture_app.js (screenshots of every screen)
docs/slides/     deck and its build script; docs/video/ demo video and its recorder
```

## Evaluation
Definitions are in `eval/README.md`, fixed before any run. Labels are `checked` by an independent blind second model pass, not a person (82% of items equal on every field, kappa 0.92 on relevance); the 40 most disputed items were then spot-checked with Claude (Opus 5.5) by Fyodor's decision, 2 dev labels changed (`eval/spotcheck.md`). No person has verified them. Prompts were tuned on dev only (D1 Renesas fire, D4 Red Sea, 77 scored items) and frozen; the test split (D2 Suez, D3 Texas storm, D5 rare earths, 108 items) ran once, on 27 Oct, and `replay.py` now refuses it.

| Result | File |
|---|---|
| Label agreement and the spot-check lists | `eval/agreement.md` |
| Triage and alerting, whole pipeline, dev, before and after tuning | `eval/results/dev_v1.md`, `eval/results/dev_v2.md` |
| Prompt changes and their effect | `docs/prompt-changelog.md` |
| The one final run on test | `eval/results/test_final.md` |
| Ablation: triage rungs and note rungs, LLM judges | `eval/ablation.md` |
| Retrieval: recall@5 and MRR on 30 pairs | `eval/retrieval.md` |
| Citations of the notes | `eval/citations.md` |
| Safety: 10 of 10 held, 9 of them never used for tuning | `eval/safety.md` |
| Agentic follow-up: measured, kept off | `eval/agentic.md` |
| MCP: identical alerts.jsonl apart from model usage fields | `eval/mcp.md` |
| Business value per disruption | `eval/value.md` |

Headline numbers, full system (prompt v2):

| | Dev | Test (unseen) |
|---|---|---|
| Relevance F1 | 0.96 | 0.94 |
| False alarms per 100 distractors | 0 | 0 |
| Time to alert, sudden events | D1 0 days | D2 0 days, D3 2 days |
| Warning time, slow events | D4 -1 day | D5 61 days |
| Citations resolving | 112 of 112 | 66 of 66 |
| USD per item, all models | 0.0065 | 0.0036 |

The one-line prompt on test: relevance F1 0.80 and 12.2 false alarms per 100 distractors.

## Concept matrix
| Concept | Task | Evidence | Slide |
|---|---|---|---|
| L1 taxonomy, workflow vs agent | 2a, 5b | Fixed pipeline; the model chooses only the exposure tool calls and the follow-up. The follow-up was measured with two triggers and kept off: the wide trigger fired on 24 dev items and lowered relevance F1 from 0.96 to 0.95 (`eval/agentic.md`). | 6 |
| L1 memory | 2a | Case store by entity: the Red Sea alerts form one case, closed by the recovery item; on test, 2 to 3 cases per disruption (as reported; see "Case grouping fix after the final run"). | 6 |
| L2 prompting | 1c, 4e | One-line vs full prompt: relevance F1 0.80 vs 0.94 and false alarms 12.2 vs 0 per 100 distractors on test. Tuning on dev restated three labelling-guide rules and added a contradiction rule; D4 went from no alert to an alert one day after the official date (`docs/prompt-changelog.md`). | 10, 11 |
| L3 chunking, embeddings, hybrid, citations | 3a, 3b, 4b | 34 documents, 537 clause chunks. Recall@5 / MRR on 30 pairs with MiniLM: vectors 0.88 / 0.74, hand-written BM25 0.87 / 0.72, hybrid 0.88 / 0.74. The evaluated pipeline ran with a hash stand-in where BM25 does the work (0.87 / 0.72); semantic vectors add little here. Notes: every citation resolves (112 of 112 dev, 66 of 66 test), every quote matches on dev. | 7 |
| L4 eval first, ladder, unseen test | 1d, 2c, 4d, 5d, 6a | Metrics written before the first run; labels checked. Ladder on dev (separate prompts, not cumulative steps): zero-shot 0.87, few-shot with the v2 rules 0.89, full v1 with company facts 0.94, full v2 tuned 0.96; LoRA on SmolLM2-135M, 5-fold on dev, 0.75, below always answering relevant (0.83) (`eval/lora.md`); retrieval lifts the Sonnet judge's note scores on all three criteria (grounded 2.67 to 3.58). Test run once: F1 0.94. Robustness checks after the freeze (`eval/robustness.md`): a pre-registered blind window of 65 autumn-2025 items, F1 0.94 and 0 false alarms on 27 near-misses, lane linking the weak spot; the corpus rewritten in new words, 95% of alert decisions unchanged; MiniLM against the hash stand-in, same alerts, all citations resolve; a live week of seven real items in November 2026, 5 of 5 relevant recognised, no false alarm (`eval/live.md`). | 9, 10, 11 |
| L5 structured output, tools, budget | 1c, 2a, 3d | Pydantic output on every model call; tools never raise; every tool call logged per alert; 0 budget trips on dev and test. | 8 |
| L5 MCP | 5c | `--mcp` pipeline flag. The whole dev pipeline in-process and over MCP: 24 alerts, 81 tool calls, alerts.jsonl identical apart from model usage fields; injection through an MCP tool result ignored, and dropped by code in an offline test. | 8 |
| L6 patterns, evals, safety | 1f, 4c, 5a | Safety 10 of 10 adversarial cases held (one of them, AD-007, shaped the v2.1 prompt rule; the other 9 were never used for tuning), with the contradictory pair checked as the plan states it (low confidence, both claims named). Sonnet and Haiku judges agree within one on 96 to 100% of scores on notes with retrieval. Pattern map in `docs/l6-summary.md`, to check against the L6 slides. | 13 |
| L7, L8 value and adoption | 2e, 6b | Renesas fire: CHF 19.6m at risk at a 120-day outage, alert on day 0. Rare earths: 61 days of warning (64.5 days gained against a weekly review); at a 120-day stop that notice covers the whole CHF 7.3m at risk. All alerts on the five disruptions cost CHF 571, almost all analyst time (`eval/value.md`). Brief: `docs/brief.md`. | 2, 4, 12, 15 |

## Limitations
- Labels are checked by an independent model pass, not yet verified by people (`label_status` `checked`).
- The corpus summaries were written from search results; the news pages could not be opened here (`docs/blocked.md`).
- The evaluated pipeline drafts notes with a hash stand-in embedder (BM25 does the work); MiniLM was measured afterwards (`eval/retrieval.md`) and is available as an option.
- The exposure agent reads the outage from the news. Early estimates were short for the rare-earth controls (30 to 60 days), so the alerts showed no gap; `eval/value.md` shows the longer-outage scenario.
- The first scored Red Sea alert is one day after the official date, because the official-date item is a few-shot example and is not scored.
- Single vendor: the note writer, both judges and both raters are Anthropic models; no person rated the notes (`eval/ratings.md`).
- Static supply base across 2020 to 2026, fixed inventory days.
- One of 24 dev alerts (ALERT-0008, D1-008) has no exposure report: the agent's get_exposure call returned CHF 6.2m at 90 days, but its final answer left out the outage, so code could not compute the report and flagged it. The same happens once on test (ALERT-0014, D5-011): triage linked the item, but the exposure agent found no supplier, site or lane of ours with confidence, so the alert carries a flag and no report.
- Of the three D1 cases on dev, one is the fire. CASE-002 is opened and closed by the same recovery item (D1-021), which the model rated severity 4 against a label of 2; CASE-003 is a Honda chip-shortage item that also links NXP and Infineon.

### Case grouping fix after the final run
Two case store bugs were fixed on 28 Oct, after the final run: an alert on two open cases updated only the oldest, and a recovery on one entity closed the whole case. Now such an alert merges the cases into the oldest, and a recovery closes a case only when it covers all of its open entities. The cases below are rebuilt from the committed `alerts.jsonl` and `items.jsonl` of each run (no model calls, no replay).

| Run | Cases per disruption, as reported | Recomputed with the fix |
|---|---|---|
| Dev (`data/runs/dev`) | D1 3, D4 1 | D1 3, D4 1 |
| Test (`data/runs/test_final`) | D2 2, D3 3, D5 2 | D2 2, D3 3, D5 1 |

No alert touched two open cases, so nothing merged; the changes come from partial recoveries. On test, D5-008 recovers only S06, so the rare-earth case stays open and D5-011 updates it instead of opening a second case. Cases that now stay open on what the recovery item did not name: on dev, the Red Sea case on S22 Hapag-Lloyd (D4-021 and D4-023 recover L1, L2 and S21) and the Honda chip item on NXP and Infineon (D1-023 recovers S01); on test, the Texas storm case on S01 (D3-008) and the second Suez case on S21 (D2-019). The reported metrics (relevance, alerts, time to alert, warning time, false alarms) are unchanged because cases do not enter them.

## Next steps
1. Students verify the labels (two spot-check lists of 20 in `eval/agreement.md`), check 20 notes' citations (`eval/citations.md`). The note ratings were done by two blind Claude raters on 28 Oct (`eval/ratings.md`); people can add their own.
2. Done 28 Oct: MiniLM index built, retrieval rerun, threshold 0.50; notes not redrafted, because the test split is closed.
3. Let the exposure agent take the outage from the case history (the longest outage reported so far for the entity), so a later, longer estimate updates the exposure.
4. LoRA rung on the checked dev labels, if the group keeps it in scope (plan 5d).
5. 10 Nov: run the MOFCOM decision through `sdm run-item` and commit its cache.

## Status
- Done (27 Oct, develop): every build task of phases 1 to 6 in `docs/plan.md` except the blocked ones below: corpus, replay and cache, triage and prompt tuning (v2, frozen), pipeline and case store, `sdm run-item`, label check on dev and test, 34 documents, retrieval with a working threshold, inbox with quiet items, evaluation v1 and v2, mitigation notes, citation check, ablation and LLM judges, safety set, agentic follow-up (measured, off), MCP behind `--mcp`, keyless `sdm demo`, the one final test run, value write-up, deck (`docs/slides/`), demo video (`docs/video/demo.webm`), demo script, slide outline, brief, L6 summary.
- Done on a laptop on 28 Oct: MiniLM index and retrieval rerun, the `final-eval` tag; see `docs/blocked.md`.
- Open for people: see `docs/blocked.md` section 5 and `PROGRESS.md`.
