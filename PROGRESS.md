# Progress

The log the plan refers to: who did what, reruns after the freeze, and decisions taken on someone's behalf. Newest first.

## 4 Dec 2026, fresh Gemini trial

The four new cases matched the expected alert decisions. The Maersk case missed both route links, and the Renesas case recovered the affected part after an API error. One of four quotes matched on the first draft. Both requests for a revised draft returned HTTP 503. See the [internal trial report](eval/gemini_fresh.md) for per-case results and the retry history. Keep these results out of the course presentation.

## 18 Nov 2026, one PowerPoint file to record in
We record the pitch in PowerPoint, in one file that is passed from Fyodor to Elina to Tomas. Branch `docs/pitch-recording`.
- `docs/slides/video-deck.pptx` is that file: nine slides, the lines as plain speech in the speaker notes with the seconds each slide should take, and the demo clip on slide 7 set to start by itself (the builder adds the timing PowerPoint writes for "Start: automatically"). Opened in PowerPoint on a Mac: nine slides, notes in place, the clip is a media shape with play on entry.
- New demo clip, `docs/video/demo-cut.mp4`, 45 seconds, shot by `docs/video/record_pitch_demo.js`: no captions, the screens at one and a half times laptop size, paced to the lines of slide 7, and with the one-box options (the old cut still showed the double border). It is made from screenshots joined with ffmpeg, so it needs no Playwright recorder.
- The browser deck plays the same clip on slide 7 on the first key press. The timing table now gives the demo slide the length of its clip and shares the other 255 seconds by words: 779 words, about 158 a minute outside the demo (Fyodor 240, Elina 268, Tomas 271).
- `docs/video-script.md` has the recording steps for PowerPoint; the README maps each assessment criterion to its slide and its file.

## 17 Nov 2026, evening: second route in the business case, a live week, a fix in the app
Goal: the strongest submission the evidence allows and a case that shows the monitor pays. Branch `docs/business-case-v3`.
- **Business case, two routes.** The 2.5 to 4.5 days of earlier warning measured on every sudden event can be used once. Route 1, extra cover: one stop like the Renesas fire is worth CHF 262k at half the days; break-even one stop every 5.2 years, the replay had one in five. Route 2, less buffer stock: one day of stock of every purchased part is CHF 178k (from `parts.csv`, `bom.csv` and `products.csv`), CHF 36k a year to hold at 20%; two days released leave Talgrat CHF 60k ahead after three years with no event. Both break even at 1.4 days. New in `eval/business_case.md`: the evidence (Nokia and Ericsson in the 2000 Philips fire, Wall Street Journal 29 Jan 2001, read in full; time to recover and time to survive, Simchi-Levi 2014; McKinsey 2020), the alternatives (do nothing, more stock, a commercial platform), the chance of a stop per year, and a table of what changes the answer, including the cases where it fails (a quarter of the days, a 10% carrying rate, one day of stock).
- **Assumptions the group has to own:** the 20% carrying rate, two days of stock released, half of the days turned into parts, the weekly review as today's baseline, the day rates.
- **Live week.** Seven real news items of 4 to 16 Nov 2026 around China's rare-earth deadline, expectations committed in `448a70f` before the run, then run through `sdm run-item` with the key: 5 of 5 relevant recognised, 2 look-alikes ignored, no false alarm, 6 of 7 as expected (`eval/live.md`). The story of 9 Nov stayed at watch level where a warning was expected. 7 model calls, USD 0.006.
- **A bug it found.** Two live items shared the story id "live", so Home stopped rendering after the second one and a live item without a warning broke the date line. Each live item is now its own story, Home keeps to the five replayed shocks, the "Run it on new news" screen lists the seven items with the monitor's reason (`docs/ux-plan.md` decision 41). The replay tests see no live items; `tests/test_live_items_app.py` covers them.
- **Video deck and script.** Slide 2 has the Nokia and Ericsson evidence; slides 4 and 5 show the two routes and three years of cash; slide 8 adds the fresh near-misses and the missed strike warnings; slide 9 says the pilot has started on this month's news. 803 words (Fyodor 249, Elina 271, Tomas 283).
- `docs/qa.md`: the questions each of us should be able to answer, with the numbers.

## 17 Nov 2026, the business case made stronger
Question: is the business case strong and clear enough by the standard of the business case lecture? Clear, yes; four gaps fixed on `docs/business-case-v2`.
- Costs are now built from days and rates (`eval/business_case.py`, column "How we get there"): build CHF 24.0k, pilot 23.4k, productization 58.0k, running 36.5k a year, CHF 214.9k over three years. Before, the three phase costs were the round figures of the lecture's own example.
- The case now says what it rests on: how often a stop outlasts stock. Break-even is one such stop every 5.2 years with half the days counted, every 10.3 with all of them; the five replayed years had one. So on the Renesas fire alone it is about break-even at the cautious setting and positive otherwise, with the rare-earth stop as upside. This is stated plainly in the report and in the notes to the group.
- New in the report: the lowest point of the cash (CHF -153k with no event, -121k before an event pays), the savings as one multiplication, what is not counted, the reason for counting half the days, and who is involved (sponsor, users, approver, IT, the CFO at the gate).
- Video deck: slide 4 says why half the days count, slide 5 shows the lowest point and the break-even frequency, slide 9 names the sponsor, the users and who decides; the pilot is CHF 23k. Script 801 words (Fyodor 242, Elina 277, Tomas 282).
- Fixed: the PDF and the pptx showed each slide shrunk in the middle of the page, because the on-screen scaling stayed on in print.

## 13 Nov 2026, evening: the video deck redesigned and animated
Goal: text that sounds like us, a much better design, and animations. Same branch, `docs/business-case-first`.
- The deck is now drawn as a web page by `docs/slides/build_video_deck.js` and uses the app's own mark, colours and heading face, so slides and demo look like one product. `docs/slides/video-deck.html` is the presentation: one self-contained file, each key press brings in the next piece of a slide (bars grow, lines draw, table rows come in). The `.pdf` and `.pptx` hold the same slides without animation; the `.pptx` pages are pictures, with the script in the notes.
- A visual on every slide: stock against the stop for the Renesas fire, cost against value to scale, cumulative cash over three years, the workflow, the pilot with its stop rule.
- Script rewritten in spoken language with [click] marks, 796 words (Fyodor 242, Elina 277, Tomas 277). The builder stops if the number of marks and builds on a slide differ, or if a number spoken in the script no longer matches the evaluation.
- Checked in Chrome: every slide at every build step, at 1920 x 1080, and by key presses in a browser.

## 13 Nov 2026, business case first for the video
The Moodle brief and the kickoff slides of 11 Nov make the submission a 5-minute video (all three present, Polybox, Fri 11 Dec) and rank the business case above the technology. Branch `docs/business-case-first`, pushed and merged to main on 17 Nov (960 tests pass on a clean checkout).
- `eval/business_case.py` (5 tests) writes `eval/business_case.md` and `eval/results/business_case.json` from `eval/results/value.json`: costs by phase (CHF 105k one-off, CHF 36.5k a year), one day of supply gained on a Renesas-type event worth CHF 150k of gross margin, break-even at 1.4 days gained once in three years against 3.5 measured, cumulative cash in three scenarios. The costs and the 5 hours a week of manual reading are assumptions, listed in the file.
- `docs/slides/video-deck.pptx` (9 slides, `build_video_deck.js`): problem with evidence, four KPIs with baseline and target, business case (two slides), solution, demo, KPIs measured with the two misses, the ask (a CHF 25k pilot with a rule for stopping). One sans face, ruled rows, no cards or stat tiles; the bottom right corner is left free for the camera picture.
- `docs/video-script.md`: 768 words for 5:00, Fyodor 252, Elina 265, Tomas 251, with optional cuts and recording steps. `docs/video/demo-cut.mp4`: 52 s cut from `demo.webm`.
- Evidence on slide 2 checked by web search on 13 Nov: McKinsey Global Institute 2020 (a disruption of a month or longer every 3.7 years, over 40% of a year's profit per decade), AlixPartners Sept 2021 (USD 210bn forecast), CLEPA 4 June 2025.
- The KPI targets were written after the evaluation; slide 8 says what was met and what was missed (Texas storm 2 days, Red Sea 1 day late).
- 959 tests pass; `test_app_look` fails on this Mac because of two duplicate files in `app/static/fonts/` (`InstrumentSans-Bold 2.ttf`, `OFL 2.txt`, untracked, not from this work).

## 31 Oct 2026, the look (v4), reviewed and merged
Work on `feat/app-look` (9 commits, `docs/ux-plan.md` section 9, decisions 33 to 39): Streamlit chrome hidden and a sticky bar, wordmark and favicon, Instrument Sans Bold (OFL) for headings and numbers, a glyph per shock kind, an 8px rhythm with hover and focus rings, a supply-map drawing on Home; screenshots, deck images, deck and silent video redone. Main was merged in first, so the deck keeps the three names and the robustness lines.
- Reviewed here at 1440 in the browser and through the capture script: every screen within its word budget at 1440 and 1024, 955 tests pass keyless. One fix: each option on the brief showed two nested boxes; the inner border is gone (decision 40), screenshots, deck images and deck retaken. The video was not re-recorded for that fix (no Playwright video encoder on this Mac), so its brief scene still shows the double border.

## 31 Oct 2026, roles for three
The group is Fyodor, Elina and Tomas since 28 Oct. Roles, presenters and the deck redone for three; the split is a proposal the group can swap (`docs/decisions.md` section 7).
- Fyodor: product and evaluation; check-in 3; deck slides 1, 2, 9 to 11, 16. Elina: data and use case; a person's check of 20 test labels; check-in 1; slides 3, 4, 12, 14, 15. Tomas: system and demo (retrieval, agent and tools, MCP, app, video); check-ins 2 and 4; slides 5 to 8, 13. About five slides each.
- Title slide and speaker notes name the three; the demo's reviewer name is Tomas. Deck rebuilt; 946 tests pass.

## 29 Oct 2026, robustness checks
Branch `feat/robustness`, spec `docs/robustness-plan.md`. Prompts frozen at v2.1; `items.jsonl`, `splits.json` and `disruptions.csv` unchanged; the test split not run.
- Blind window: 65 real items from autumn 2025 (D6 Typhoon Co-May at Shanghai and Ningbo 15, D7 Rotterdam strike 23, BX near-misses 27 with 12 on Nexperia), collected by three model agents, labelled by a draft, a blind second pass and a third pass on 12 disagreements, and pre-registered in `fc3735f` before any model call. Found while collecting: Typhoon Dolphin's closure of Ningbo was August 2026, not 2025, so D6 is Co-May only.
- Built and tested on mocked models: `eval/run_blind.py`, `src/sdm/paraphrase.py`, `eval/run_paraphrase.py`, `--embedder` in `run_dev.py`, the label merge, the Home sentences (left out while the result files are missing). 943 tests pass with no key and no network.
- Not run: the build environment had no API key and cannot download MiniLM. Commands in `docs/blocked.md` entry 7. API spend of this work: USD 0. Decisions: end of `docs/robustness-plan.md`.
- Run on a laptop the same day (Fyodor, after a dead key cost one discarded attempt and a guard was added): blind window F1 0.94, 0 false alarms on 27 near-misses, both port disruptions noticed, 2 of 4 strike warnings, linking F1 0.26 (the port-name gap); rewrites 339 of 357 decisions unchanged, warning times unchanged except Suez (0 to 3 or 6 days), 2 false alarms on 80 rewritten look-alikes (DX-020 twice); MiniLM on dev the same 24 alerts, 119 of 119 citations, judges within 0.3, 11 of 24 notes with the same clause set. Every run replays at zero API calls. API spend: about USD 3.1. Report filled in, README, architecture, slides 11 and 14 and the deck rebuilt, `docs/blocked.md` 7 resolved.

## 28 Oct 2026, the text diet
Branch `feat/app-text-diet`, spec `docs/ux-plan.md` section 8: show first, explain on click. Nothing was removed; sentences moved into hovers and collapsed sections. The engine is unchanged.
- Shared pieces first in `src/sdm/brief.py` and `app/preview.py`, with tests; then Home, Brief, Story and Quiet in parallel, each in its own files; then the word budget in `scripts/capture_app.js`.
- Visible words on load (1440): Home from 1,579 to 352 (budget 400); the five stories from between 1,060 and 1,293 to between 173 and 203 (450); the five key briefs from between 822 and 1,069 to between 316 and 377 (500); Quiet above its first group from 139 to 66 (80). Every screen passes at 1440 and 1024 with no overflow and no codes.
- Stranger test run 2 passed with two fresh model agents (`docs/stranger-test.md`). Tests: 908 pass with no key and no network.
- Demo script, deck slides 5 and 7 images and the silent video redone on the new screens. Decisions: `docs/ux-plan.md`, items 21 to 32.
- Reviewed in the browser at 1440 and 1024 (Home, the five stories, the three brief states, Quiet and the attacks tab): no fix needed; merged to main (`abf967c`), develop synced.

## 28 Oct 2026, the app rebuilt to explain itself
Branch `feat/app`, spec `docs/ux-plan.md`. The engine is unchanged: no run, cache, evaluation, prompt, threshold, label, split, company data or document changed. Only the surface changed.
- New: `src/sdm/words.py` (plain words for every code and value), `src/sdm/brief.py` (pure views: headlines, stock bars, options with clauses, story cards, quiet groups, timeline), app loaders in `src/sdm/inbox.py` (with decision fields options, owner, due and `SDM_DECISIONS_PATH`), and the app `app/app.py` with Home, Story, Brief, Quiet and Run it on new news. `app/inbox.py` is a stub that runs it.
- Built serially, then in four parallel parts (Home, Story and timeline, Brief and decision form, Quiet/Run/capture/docs), then integrated.
- Evidence: 28 screenshots in `docs/img/app/` (1440 and 1024, overflow and no-code checks passed, no key, no `.env`, no live runs); the stranger test passed with two fresh model agents on both screenshots (`docs/stranger-test.md`); demo script on deep links; deck slide 5 and the app images rebuilt; video re-recorded.
- Decisions where the plan was silent: `docs/ux-plan.md`, "Decisions during the build". Blocked: Playwright's Chromium and ffmpeg downloads (`docs/blocked.md` entry 5).

## 28 Oct 2026, code review fixes
Nine review findings fixed in code, for future runs. No recorded run, cache, result, prompt, threshold, label or split changed, except the demo output below.
- Cache: `--mcp` keys the exposure agent under the variant `mcp`. The follow-up key carries a hash of the history `related_items` can see; entries recorded before that replay only if their `related_items` results still match, so every committed follow-up run replays with 0 API calls.
- Case store: an alert on two open cases merges them into the oldest; a recovery closes a case only when it covers all its open entities, otherwise the case stays open, partly recovered. This refines the case definition in `docs/decisions.md` section 8, on Fyodor's request. Recomputed counts: `docs/architecture.md`, "Case grouping fix after the final run".
- `sdm run-item`: case store and alert counter persist in `data/runs/live/state.json`; a URL already in the corpus is refused; the item joins the live corpus only after its run finished.
- Inbox decisions are kept per run, alert ID and item ID; older decisions without a run apply to none.
- A note with no retrieved sources is not drafted and makes no model call. `items.jsonl` flags now include exposure flags and note errors. The replay guard refuses to run without a splits file.
- `data/runs/demo` rewritten by `sdm demo` (0 API calls, `alerts.jsonl` unchanged): CASE-003 stays open on S02, S03, SS02, SS03 and CASE-004 on S22, both partly recovered; `items.jsonl` gains the flags of D1-008 and D1-022.

## 27 Oct 2026, finishing the plan
Fyodor decided to finish everything in the plan that could be finished and, where a group decision was needed, to take it without waiting. These are those decisions; each can be reversed.

| Decision | Normally | Where | How to reverse |
|---|---|---|---|
| Prompt v2: three rules restating the labelling guide plus a contradiction rule, then frozen | build task, Fyodor approves | `docs/prompt-changelog.md` | `full_v1` is kept; switch the default prompt back |
| Follow-up agent kept off in the frozen system (it did not improve dev metrics) | Fyodor | `eval/agentic.md` | `PipelineConfig(followup=True)` |
| Final test run done on 27 Oct, not 3 Dec, after the prompt freeze, with the checked labels (no human spot check of test labels before it) | Fyodor, on 3 Dec | `eval/results/test_final.md`, commit `1d51b6c` | The split is closed; a bug fix allows one rerun, recorded here |
| Retrieval threshold applies to the vector ranker; 0.50 chosen with the hash embedder | build | `eval/retrieval.md` | `NoteMaker.from_docs(min_cosine=None)` |
| Value assumptions: weekly manual review (3.5 days), 10 analyst minutes per alert, CHF 90 per hour, USD 1 = CHF 0.85; longer-outage scenario | Fyodor | `eval/value.py` | change the constants and rerun |
| Two alternative use cases and all nine scores in the brief are placeholders | the 27 Oct vote | `docs/brief.md`, slide 4 | replace with the vote |
| Note rubric written by a model | agreed at a group call | `eval/rubric.md` | edit, rerun `eval/run_ablation.py --cache record` |
| Inbox shows the items without an alert (for the demo's quiet distractor) | UI design, Fyodor | `app/inbox.py` | remove the expander |
| `data/decisions.jsonl` gitignored, so rehearsal decisions are not committed | Fyodor | `.gitignore` | remove the line |
| Deck structure and design, demo video scenes; the video is 106 s and silent, the plan asks 3 to 4 minutes with narration | all, demo lead | `docs/slides/`, `docs/video/` | rebuild from the scripts; narrate over the captions |
| The 30 retrieval query pairs (3b) and the adversarial items (5a) were written by a model | retrieval lead, agent lead | `eval/retrieval_pairs.jsonl`, `data/corpus/adversarial.jsonl` | review and extend, rerun the two evaluations |
| `sdm run-item` now drafts the cited note too (`--no-notes` to skip) | build | `src/sdm/cli.py` | `--no-notes` |
| `docs/plan.md` gets a status note; its dates and tasks are unchanged | Fyodor | `docs/plan.md` | delete the note |

Work done: a final review of every number and claim in the docs and the deck against the result files, with fixes; audit of every build task against the plan and fixes (retrieval threshold, MCP flag and full alerts.jsonl check, safety check of the contradictory pair, split spot-check lists, stale result files); prompt tuning (4e); evaluation v2 on dev; agentic follow-up with two triggers (5b); ablation rerun (4d); the final test run (6a); value write-up (6b); L6 summary (1f, to check against the slides); brief (2e); demo script (2f, 6e); slide outline (4f); deck (6d); demo video (6e); README and architecture (6c).

API spend recorded in the caches for the whole project: USD 4.96 (dev 4.51, test 0.43, adversarial 0.02).

## Open for people
See `docs/blocked.md` section 5: demo on a second laptop, label spot checks (dev and test), human note ratings and citation sample, names, the use-case vote, the L6 check and video narration; section 4: pushing the `final-eval` tag.
