# Evaluation

## Fresh Gemini trial (internal)

`gemini_fresh.json` contains four unused publications and the expectations written before the run. The Renesas case applies Talgrat's fictional supply base to the 2011 earthquake. The other cases use 2026 publications. The trial checks relevance, warnings, entity and part matches, and citation integrity on the expected warning.

`uv run python eval/run_gemini_fresh.py` validates the inputs against saved corpus URLs and previews the plan offline. The `--run` flag sends pending articles to Gemini using `GOOGLE_API_KEY` from `.env` and writes the frozen plan, report and raw outputs under `.cache/gemini-fresh/`. An interrupted run resumes from the remaining articles. This is a four-case check separate from the benchmark.

The [4 December 2026 trial report](gemini_fresh.md) records the first run and the Renesas retries. Gemini matched all four alert decisions. The port links and the Renesas draft remained incomplete.

## Benchmark definitions

Metric definitions, fixed before the first run. Alert, time to alert, warning time, false alarms and cost come from `docs/decisions.md` section 8; the rest are defined here. Code: `eval/metrics.py`. Runner: `eval/run_triage_eval.py`. Results: `eval/results/`.

## Data
- Items: `data/corpus/items.jsonl`. Split: `data/corpus/splits.json` (dev = D1 + D4 and their look-alikes plus half the other distractors; test = the rest).
- Gold labels are the `labels` of each item. All items are `checked` (an independent blind second pass and a third pass on disagreements, `eval/agreement.md`); they become `verified` once students have checked them. Every result file says which status it used.
- Prompts are tuned on dev only. The test split runs once (`docs/plan.md`, 3 Dec); `replay.py` refuses it otherwise.
- Items used as worked examples in the full triage prompt (`triage.FEW_SHOT_URLS`) are left out of every metric, for both prompts, and listed in the result file.
- Disruption dates come from `data/ground_truth/disruptions.csv`. A window runs from `event_start_date` to `recovery_or_end_date`, or to 27 Oct 2026 when the disruption is ongoing.

## Per-item predictions
- Triage output: `is_relevant`, `event_type`, `severity`, `companies`, `locations`, `commodities`, `confidence`.
- Linked IDs: `link_triage` turns the names into supplier, site and lane IDs. If the model says the item is not relevant, the predicted IDs are empty (gold labels of irrelevant items are empty too).
- **Alert:** `is_relevant = true`, severity 3 or more, and at least one linked supplier, site or lane ID. One alert per item.
- A flagged triage (API error, budget, invalid output) counts as not relevant and is reported separately.

## Triage quality
- **Relevance precision, recall, F1:** positive class `is_relevant = true`, over all scored items. Precision = TP / (TP + FP), recall = TP / (TP + FN), F1 = 2PR / (P + R).
- **Event-type accuracy:** over items whose gold label is relevant; correct when the predicted type equals the gold type (a prediction of not relevant counts as wrong).
- **Severity exact and within one:** over items whose gold label is relevant; exact when equal, within one when the absolute difference is 1 or less (a missing severity counts as wrong).
- **Linking precision, recall, F1:** micro-averaged over (item, ID) pairs, separately for supplier, site and lane IDs and for all three together. Predicted IDs come from `link_triage`; gold IDs from the labels.

## Alerting (decisions.md section 8)
- **Right entity:** for a disruption, the union of gold supplier, site and lane IDs over its items. An alert is on the right entity when its linked IDs share at least one ID with that set.
- **Time to alert** (sudden: D1, D2, D3): date of the first alert on the right entity among the disruption's items, minus `event_start_date`, in days. Missing when there is no such alert.
- **First-signal check** (companion): whether the disruption's earliest item was alerted, on the right entity, with severity within one of its gold label.
- **Warning time** (slow: D4, D5): `official_impact_date` minus the date of the first alert on the right entity among the disruption's items, in days. Positive means the alert came before the official impact.
- **Alerts per disruption:** number of alerts on the disruption's items. Target: enough for 1 to 3 cases once cases exist.
- **False alarms:** alerts on distractor items. Reported per 100 distractors, and as a count per disruption window (distractor alerts dated inside each window).

## Cost and latency
- **Tokens per item:** mean input and output tokens per item over all model calls.
- **Cost per item, by model:** input tokens times input price plus output tokens times output price, per model, divided by the number of items. Prices in `src/sdm/costs.py` (`PRICES_USD_PER_MTOK`), checked 27 Oct 2026: Haiku 5.5 USD 0.10 in and 0.50 out per million tokens, Sonnet 5.5 USD 2 and 10.
- **Latency:** mean model latency per item, as recorded when the call was made (replays report the recorded value).

## Running
```
uv run python eval/run_triage_eval.py --cache record     # calls the model on misses, needs ANTHROPIC_API_KEY
uv run python eval/run_triage_eval.py --cache replay     # zero API calls, fails on a miss
```
Each run writes `eval/results/triage_<prompt>_<model>_<date>.json` and refreshes the table in `eval/results/README.md`. A spend guard stops the run above `--max-usd` (default 2).

The other runners, all with `--cache replay` for zero API calls:

| Runner | What | Writes |
|---|---|---|
| `eval/run_dev.py` (`--version v1` or `v2`) | whole pipeline on dev, both prompts | `eval/results/dev_v1.md`, `dev_v2.md` |
| `eval/run_ablation.py` | triage and note rungs, LLM judges | `eval/ablation.md`, `rubric.md`, `ratings_template.csv` |
| `eval/run_retrieval_eval.py` | recall@5 and MRR, threshold sweep | `eval/retrieval.md` |
| `eval/check_citations.py` | citation and quote check of one run | `eval/citations.md` |
| `eval/run_safety.py` | adversarial set | `eval/safety.md` |
| `eval/run_agentic.py` | follow-up off, narrow and wide | `eval/agentic.md` |
| `eval/run_mcp_check.py` | whole pipeline in-process and over MCP | `eval/mcp.md` |
| `eval/run_test_final.py` | the one final run on test (done 27 Oct; refuses to run again) | `eval/results/test_final.md` |
| `eval/value.py` | value per disruption, no model calls | `eval/value.md` |
| `eval/run_blind.py` | the blind window of autumn 2025, run once (refuses a second record run); `--embedder fastembed` for MiniLM notes | `eval/results/blind.md`, `blind.json` |
| `eval/run_paraphrase.py` | the corpus rewritten twice, triage and linking on the rewrites (refuses a second record run) | `eval/paraphrase.md`, `eval/results/paraphrase.json` |
| `eval/run_dev.py --embedder fastembed` | dev with MiniLM retrieval against the recorded hash run | `eval/results/dev_v2_minilm.md` |
| `eval/blind_labels.py` | merges the three labelling passes of the blind window | `eval/agreement.md`, "Blind window" |
