# Blocked or partly blocked work

Things that could not be done in the build environment, the reason, and what was done instead. Each entry names what a group member needs to do on a normal laptop.

## 1. News pages could not be opened (corpus, task 1a)
- Reason: the cloud environment's network policy refuses direct page fetches to news sites (HTTP 403 on CONNECT), for example nippon.com, cnbc.com, renesas.com, clepa.eu.
- Done instead: every corpus item was confirmed from web search results (URL, headline and date as returned by search). Each item's `notes` says so.
- To do: during label verification, open a sample of URLs and check date and headline.

## 2. Embedding model download (tasks 2d, 3a, 3b): resolved 28 Oct
- Reason: fastembed downloads `sentence-transformers/all-MiniLM-L6-v2` from huggingface.co, which the network policy refuses. A download of the same model from another public mirror was refused by the environment's rules, so it was not attempted further.
- Effect: `scripts/build_index.py` cannot build `data/index/docs_index.json` here, so no index file is committed. The retrieval evaluation reports BM25 as is, and vector and hybrid numbers with the deterministic `HashEmbedder` (hashed words, not a semantic model). They are labelled as such wherever they appear, slide 7 of the deck included, until MiniLM numbers replace them.
- Resolved 28 Oct on a laptop: index built and committed (`data/index/docs_index.json`, 537 chunks), retrieval rerun with MiniLM: vector 0.88 / 0.74, BM25 0.87 / 0.72, hybrid 0.88 / 0.74 (recall@5 / MRR), threshold 0.50 (`eval/retrieval.md`). The evaluated pipeline stays on the stand-in, where BM25 does the work (0.87 / 0.72); see `eval/retrieval.md`.

## 3. LoRA fine-tuning rung (task 5d): resolved 28 Oct
- Reason: the base model SmolLM2-135M downloads from huggingface.co, which the network policy refuses (same block as entry 2), and the course lab repository (github.com/Agentic-Systems-Lab/lecture-3-finetuning) is outside the GitHub access of the build environment, so it was not opened.
- Effect: no LoRA column; the adaptation ladder in `eval/ablation.md` stops at prompting plus retrieval. The plan lists LoRA as the first thing to cut if behind.
- Resolved 28 Oct on a laptop: the course lab setup (SmolLM2-135M, LoRA rank 4, 4 epochs), 5-fold cross-validation on the checked dev labels: relevance F1 0.75, against Haiku 0.96 and always relevant 0.83; event type 65% against 98%. Dev only, the test split stays closed (`eval/lora.md`, `eval/lora/`).

## 4. The `final-eval` tag (task 6a): resolved 28 Oct
- Reason: the build environment's git proxy refuses tag pushes (HTTP 403); branch pushes work.
- Done instead: the tag exists in the build environment only. The final run is commit `1d51b6c` ("Record the one final run on the test split") on `develop`.
- Resolved 28 Oct: tag `final-eval` on `1d51b6c` pushed from a laptop.

## 5. Playwright's Chromium download (app screenshots, 28 Oct)
- Reason: `npx playwright install chromium` for Playwright 1.49.1 downloads its Chromium from a CDN that the network policy refuses.
- Done instead: the capture scripts (`scripts/capture_app.js`, `docs/slides/capture_screens.js`, `docs/video/record_demo.js`) take the browser from the environment. Here they ran with the repo's Playwright 1.49.1 driving a newer Chromium already on the machine: `CHROMIUM_PATH=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome node scripts/capture_app.js`. If a Playwright version cannot drive that Chromium, `PW_MODULE=/path/to/another/playwright` requires another Playwright install instead. The video recording also needs Playwright's own ffmpeg, which the same block refuses, so `docs/video/record_demo.js` ran with `PW_MODULE=/opt/node22/lib/node_modules/playwright` (the environment's global Playwright and its ffmpeg). On a Mac: `npx playwright install chromium` or `CHANNEL=chrome`.
- To do on a laptop: `npm i playwright@1.49.1 && npx playwright install chromium` at the repo root, or use Chrome with `CHANNEL=chrome` on a Mac; no other change.

## 6. Checks that need a person
These cannot be done by a model without faking a human result, so they are prepared and left open.
- Keyless demo on another member's laptop (plan 5f): `uv run sdm demo`, then `uv run streamlit run app/app.py`; checklist in `docs/demo-script.md`. Checked 28 Oct from a fresh clone of `develop` with no key and no `.env`: 55 items replayed, 0 API calls, 24 alerts in 4 cases, the old inbox rendered. The new app (`app/app.py`) is checked keyless by its tests and by `scripts/capture_app.js` at 1440 and 1024 wide. Still to do on a second laptop.
- Spot checks of labels (plan 2c and 5e): done on 28 Oct with Claude (Opus 5.5) by Fyodor's decision, not by a person: 38 of 40 agreed, 2 dev labels changed, dev rescored from the recorded outputs (`eval/spotcheck.md`). A person can still verify labels later; any change is rescored the same way, with no model calls.
- Note ratings (plan 4c): done 28 Oct by two blind Claude (Opus 5.5) raters by Fyodor's decision, not by people (`eval/ratings.md`).
- Human citation sample of 20 (plan 4b): listed at the end of `eval/citations.md`.
- Names: done 28 Oct (roles table in `docs/decisions.md` section 7, `docs/plan.md`, `docs/brief.md`, title slide); the split of the four roles is a proposal.
- The 27 Oct use-case vote: done 28 Oct (5 of 5 for the monitor; the alternatives were a procurement quote analyst and a regulation change tracker); `docs/brief.md` and slide 4 say the scores were written afterwards.
- L6 summary: check `docs/l6-summary.md` against the L6 slides.
- The live item on 10 Nov (plan 2b): done on 17 Nov as a live week of seven real items around the rare-earth deadline, with expectations committed before the run (`eval/live.md`); the app shows them on the "Run it on new news" screen.
- Video narration: the three of us record the 5-minute pitch in `docs/slides/video-deck.pptx` (lines in the speaker notes, steps in `docs/video-script.md`). Still to do, and only people can do it.

## 7. Robustness checks (29 Oct): resolved the same day on a laptop
All runs below were done on 29 Oct 2026 with the key, each replayed at zero API calls, and committed (`eval/robustness.md`). A first attempt got a 401 on every call because the key in `.env` had stopped working; that run was discarded, and since then a record run with a model API error writes nothing (`eval/run_dev.py`, `api_error_items`). The entry stays as the record of what was blocked.

The code, the tests, the blind items with checked labels and the pre-registration (`fc3735f`, "Pre-register the blind window") are on `feat/robustness`. Two things stopped the runs in the build environment.

**No API key in the build environment.** `ANTHROPIC_API_KEY` was not set in the cloud environment, so no model call was made. Run on a laptop with the key, from a clean checkout of the branch, in this order (each runner has a USD 3 spend guard; the plan expects under USD 5 in all):
```bash
uv run python eval/run_blind.py --cache record        # the blind run, hash embedder: data/runs/blind/, blind_minimal/
uv run python eval/run_blind.py --cache replay        # must print "API calls 0"
uv run python eval/run_paraphrase.py --cache record   # 374 rewrites, then triage on both prompts
uv run python eval/run_paraphrase.py --cache replay   # must print "API calls 0"
```
Commit `data/cache/blind.jsonl`, `data/runs/blind/`, `data/runs/blind_minimal/`, `eval/results/blind.md` and `.json`, `data/cache/paraphrase.jsonl`, `data/corpus/paraphrase.jsonl`, `data/runs/paraphrase/`, `eval/paraphrase.md` and `eval/results/paraphrase.json`. Report every result as it comes out; nothing is tuned afterwards. Each record run refuses to run a second time once its report exists.

**MiniLM, pending laptop** (the download is blocked here, entry 2). The index is committed (`data/index/docs_index.json`); rebuild it with `uv run python scripts/build_index.py` only if it is missing. Then:
```bash
uv run python eval/run_dev.py --embedder fastembed --cache record     # dev only; alerts must equal data/runs/dev
uv run python eval/run_dev.py --embedder fastembed --cache replay     # must print "API calls 0"
uv run python eval/run_blind.py --embedder fastembed --cache record   # after the hash blind run above
```
Commit `data/runs/dev_minilm/`, `eval/results/dev_v2_minilm.md` and `.json`, `data/runs/blind_minilm/`, `eval/results/blind_minilm.md` and `.json`, and the new lines of `data/cache/dev.jsonl` and `data/cache/blind.jsonl`. No MiniLM run on the test split: it runs once, and it has run.

**After the runs** (the reporting that needs numbers): fill in "What came out" in `eval/robustness.md` and the three README lines from the result files; add slide 11's blocks "fresh news, autumn 2025" and "the same stories in new words" and slide 14's measured embedder difference to `docs/slides-outline.md` and `docs/slides/build_deck.js`, with the speaker notes, and rebuild the deck. The Home sentences need nothing: they appear once `eval/results/blind.json` and `paraphrase.json` exist.
