# Supplier disruption monitor

An early-warning system for a factory's suppliers. It reads news about the companies, plants and shipping routes a manufacturer depends on, works out which parts and products a disruption would hit and how much revenue is at stake, and drafts what to do with the contract clauses each step rests on. A person approves, edits or rejects every draft. The system never contacts a supplier or places an order.

![Home screen](docs/img/app/home-1440.png)

We tested it on five real supply shocks, replayed day by day: the Renesas chip plant fire (2021), the Texas winter storm that shut NXP and Infineon (2021), the Suez blockage (2021), the Red Sea attacks (from December 2023) and China's rare-earth export controls (2025). The company is invented: Talgrat Drive Systems, a Swiss maker of e-bike and servo motors with 23 real suppliers, 22 supplier sites, 19 parts, 5 products and 5 inbound shipping lanes.

## Try it

Needs [uv](https://docs.astral.sh/uv/). No API key: the app replays the model answers recorded on 27 Oct 2026.

```bash
git clone https://github.com/larchline902/supplier-disruption-monitor
cd supplier-disruption-monitor
uv sync
uv run streamlit run app/app.py     # opens the app in your browser
uv run pytest                       # offline, no key
```

A good first path: Home, then "A fire at the only factory that makes our motor control chip", then "What we should do".

## What it does

For each news item, in date order:

1. Triage (Claude Haiku 5.5): relevant or not, event type, severity 1 to 5, the companies and places named. The news text is treated as untrusted data.
2. Linking (code): names and places to Talgrat's suppliers, sites and lanes.
3. Alert: relevant, severity 3 or more and linked to something Talgrat buys. Alerts open or update a case, so one disruption becomes one case.
4. Exposure (an agent with four tools, also served over MCP): which parts and products are hit, days of stock against the expected stop, sales at risk. The model picks the IDs; code does the arithmetic, so no number on screen comes from a model.
5. Retrieval: the relevant clauses from 34 invented contracts and playbooks (embeddings and BM25 merged by rank fusion).
6. Brief (Claude Sonnet 5.5): what to do, citing a clause for every step and naming what the documents do not say.
7. A person approves, edits or rejects it.

![A brief for the Renesas fire](docs/img/app/brief-renesas-1440.png)

The brief leads with four numbers (stock, stop, days short, sales at risk); the reasoning and the trace sit in collapsed sections. Each screen has a word budget that a script checks (`scripts/capture_app.js`). Design notes: `docs/ux-plan.md`. Architecture: `docs/architecture.md`.

## How well it works

The prompt was tuned on the dev split only and then frozen. The test split ran once, on items never used for tuning.

| | Dev (77 items) | Test (108 items) |
|---|---|---|
| Relevance F1 | 0.96 | 0.94 |
| False alarms per 100 distractors | 0 | 0 |
| Time to alert, sudden events | Renesas fire: 0 days | Suez: 0 days; Texas storm: 2 days |
| Warning time, slow events | Red Sea: -1 day | Rare-earth controls: 61 days before impact |
| Note citations resolving | 112 of 112 | 66 of 66 |
| Cost per item, all models | USD 0.0065 | USD 0.0036 |

The one-line prompt baseline on test: F1 0.80, 12.2 false alarms per 100 distractors. Safety: 10 of 10 adversarial cases held (one of them, AD-007, shaped the v2.1 prompt rule; the other 9 were never used for tuning). MCP: identical alerts in-process and over MCP, apart from the model usage fields. Value: on the rare-earth controls, the 61 days of warning plus the weekly reading lag (64.5 days gained) would cover the whole CHF 7.3m at risk of a 120-day stop (`eval/value.md`). Total API spend for the project: USD 4.96.

Robustness checks after the freeze (`eval/robustness.md`, 29 Oct 2026, nothing tuned afterwards):
- Blind window: 65 real news items from autumn 2025 the system had never seen (two port disruptions on our lanes, 27 near-misses including the Nexperia crisis), labels checked and committed before any model call. Relevance F1 0.94, 0 false alarms on the 27 near-misses, both port disruptions noticed, 2 of 4 strike warnings raised: the lane linker knows the chokepoints, not the port names (`eval/results/blind.md`).
- The 187 items rewritten twice in new words: 339 of 357 alert decisions unchanged (95%), warning times unchanged except Suez (0 to 3 or 6 days), 2 false alarms on 80 rewritten look-alikes, both on one borderline item (`eval/paraphrase.md`).
- The dev pipeline rerun with MiniLM instead of the hash stand-in: the same 24 alerts, 119 of 119 citations resolve, judges within 0.3, 11 of 24 notes cite the same clause set (`eval/results/dev_v2_minilm.md`).
- Live week, 17 Nov 2026: seven real news items of 4 to 16 Nov around China's rare-earth deadline, expectations committed before the run. All 5 that concern our magnet suppliers recognised and kept at watch level, 2 look-alikes ignored, no false alarm; one story where a warning was expected stayed at watch level (`eval/live.md`).

Business case (`eval/business_case.md`, computed from the evaluation and the company data): about CHF 215k over three years, which breaks even at 1.4 days of earlier warning; the replays gave 2.5 to 4.5 days. It is a case under stated assumptions for an invented company, and the file lists what would change the answer.

## Limits and next steps

- Linking knows the shipping chokepoints but not port names, which is why 2 of 4 port-strike warnings were missed in the blind window. Next: port and terminal names per lane, then rerun the blind window.
- The labels were checked by a second, blind model pass and a spot check of the 40 most disputed items, not yet by people.
- It replays recorded news. A pilot would read a live news feed and real ERP data (bill of materials, stock, open orders) and measure the reading time saved for the people who now scan the news by hand.

## The app

`app/app.py` opens on Home: what the monitor is, five tiles read from the evaluation files, and the five real supply shocks as stories, with a preview of the Renesas fire's key brief. Each story has a timeline and a date slider ("What Talgrat knew"); each warning has a brief in plain words that shows four numbers first (stock, stop, days short, sales at risk), then what we buy from the supplier, the stock bars, what to do with the contract clauses it rests on one click away, and an approve, edit or reject step. Sentences behind a number sit in its hover or in a collapsed section (`docs/ux-plan.md` section 8). Quiet lists what the monitor read and kept quiet, and the attacks it ignored. Run it on new news needs an API key and says so when there is none.

- Screens and links: `/`, `/story?story=D1`, `/brief?story=D1&alert=ALERT-0014`, `/quiet?story=D1`, `/run`. The link is the state, so any screen can be opened directly.
- Keyless: every screen reads committed files (runs, evaluation results, company data, ground truth). No model is called, and no number on screen is computed by a model.
- Plain words come from `src/sdm/words.py` (every code to a name); `src/sdm/brief.py` turns a warning into the brief as data (pure functions, tested). Codes appear only in the collapsed "Why it thinks so" and "Trace" sections.
- Decisions go to `data/decisions.jsonl`, or to the file in `SDM_DECISIONS_PATH` (a scratch file for a shared laptop or a recording).
- Screenshots of every screen at 1440 and 1024 wide: `node scripts/capture_app.js` with the app running (checks overflow and codes on the surface; see the script's header).

For new articles, set `SDM_PROVIDER` in your environment or in the local `.env` (copy `.env.example`, which lists the settings). Set the API key for the selected provider:

| `SDM_PROVIDER` | API key |
|---|---|
| `anthropic` (default) | `ANTHROPIC_API_KEY` |
| `openai` | `OPENAI_API_KEY` |
| `gemini` | `GOOGLE_API_KEY` |

Restart the app after editing `.env`, then open **Run it on new news**. The historical demo and benchmark use the recorded Anthropic outputs.

## Commands

| Command | What it does |
|---|---|
| `uv run sdm demo` | Replays the dev items of D1 and D4 through the whole pipeline from the cache, zero API calls |
| `uv run sdm run-item --url ... --headline ... --date ... --summary ...` | Adds one pasted news item and runs it through the pipeline, note included (`--no-notes` to skip) |
| `uv run python -m sdm.pipeline --split dev --cache replay --notes` | The pipeline on dev; writes `data/runs/dev/` |
| `uv run python -m sdm.pipeline --split dev --cache replay --notes --mcp` | The same, with the exposure tools over MCP |
| `uv run python eval/run_dev.py --cache replay` | Evaluation v2 on dev, both triage prompts (`--version v1`: before tuning) |
| `uv run python eval/value.py` | Business value per disruption |
| `uv run python eval/run_ablation.py --cache replay` | Ablation tables and the LLM judge |
| `uv run python eval/run_safety.py --cache replay` | Safety run on the adversarial set |
| `uv run python eval/run_retrieval_eval.py` | Retrieval recall@5 and MRR |
| `uv run python scripts/build_index.py` | Builds the MiniLM index from `data/docs/` (downloads the model once) |
| `uv run python -m sdm.mcp_server` | Serves the company tools over MCP (stdio) |

`--cache replay` never calls a model and fails loudly if an output is missing; `--cache record` calls the model on a miss and stores the answer in `data/cache/`. The test split ran once, in the final run of 27 Oct; `replay.py` refuses it from then on.

## Layout

```
app/              Streamlit app (app.py; screens in app/views/)
data/company/     fictional company: suppliers, sites, parts, BOM, products, lanes (v1.0)
data/corpus/      news items, labels, splits, adversarial set
data/docs/        34 invented playbooks, contracts and policies
data/cache/       recorded model outputs (committed, for keyless replay)
data/runs/        pipeline outputs (alerts, per-item log, cases)
data/ground_truth/  the five disruptions: dates, sourced signals, distractors
docs/             architecture, decisions, plan, data, documents, corpus and labelling guides, blocked work
eval/             metric definitions, runners, results
src/sdm/          the package
tests/            pytest tests, offline with mocked models
```

## Team and how it was built

A course project for *Building Agentic AI Systems for Industry Transformation* at ETH Zurich (autumn 2026), by Fyodor Batchkala, Elina Teplygina and Tomas Pinto Ferreira Dias. Most of the code was written by AI coding agents (Claude Code) working from our written plan, decisions and reviews (`docs/plan.md`, `docs/decisions.md`); `PROGRESS.md` is the build log. This public copy starts from the final course version (December 2026).

Where each assessment criterion of the course is answered:

| Criterion | In the video | In this repository |
|---|---|---|
| The industry problem, with evidence | slide 2 | `docs/brief.md`; sources in `eval/business_case.md`, "Why earlier warning is worth money" |
| Relevant KPIs | slide 3 | `eval/README.md` (definitions, fixed before the first run) |
| Business case mapped to the KPIs | slides 4 and 5 | `eval/business_case.md`, built by `eval/business_case.py` from the evaluation and the company data |
| Agentic proof of concept, principled approach | slides 6 and 7 | the app (`uv run streamlit run app/app.py`, no key needed), `docs/architecture.md`, `docs/course-patterns.md` |
| Performance on the KPIs | slide 8 | `eval/results/test_final.md`, `eval/robustness.md`, `eval/live.md` |
| All team members present | all three speak | `docs/video-script.md` |

The pitch video was the course submission and is not in this repository. The deck is `docs/slides/video-deck.html` (arrow keys to move, F for full screen), with a PDF and a pptx next to it.
