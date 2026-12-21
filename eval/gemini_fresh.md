# Fresh Gemini trial

**Internal evaluation, 4 December 2026.** Keep these results out of the course presentation. The four expectations were recorded in the [trial plan](gemini_fresh.json) before any trial calls. The run used Gemini 3.5 Flash-Lite through the project's `run-item` workflow. The 2011 Renesas case applies Talgrat's fictional supply base to a historical event. The other three sources are from 2026.

Gemini matched the expected relevance and alert decisions on **4 of 4 items**. The first run matched every planned check on **0 of 4 items**. The four cases document specific behaviors on unseen articles and are too few to estimate general alert accuracy.

| Case | Expected | Observed on the first run |
|---|---|---|
| GF-01 · Renesas earthquake | Natural-hazard alert, Renesas and Naka (`S01`, `SS01`), part `PT01`, valid cited draft | Severity-4 alert and both links correct. The exposure call returned HTTP 503. The draft's seven clause references resolved, and one of its four quotes matched a cited clause. |
| GF-02 · Maersk port delays | Relevant logistics item, watch without an alert, link Maersk and routes `L1` and `L2` | Relevant, severity 1, no alert. Linked Maersk (`S21`) and missed both routes. Assigned `other` as the event type. |
| GF-03 · NXP dividend | Irrelevant, no alert, no event type | Irrelevant and no alert. Linked NXP (`S02`), which the trial allowed, and assigned `financial` as the event type. |
| GF-04 · Intel fab shutdown | Irrelevant, no alert, no entities or event type | Irrelevant, no alert, and no linked entities. Assigned `site_incident` as the event type. |

## Renesas retries and citation check

The first draft attributed a news-summary statement about Renesas expecting to cover roughly 70% of orders due by the end of May to the fictional contract preamble. The clause existed, but did not contain that statement. The same kind of mismatch accounted for three of the four quote checks.

The first retry reused the original classification and recovered the exposure calculation. It identified `PT01` under a 112-day outage assumption. The source described a limited restart and partial fulfillment, so the trial treated the resulting sales exposure as a scenario estimate. Gemini returned HTTP 503 when asked for a revised draft with the exposure findings. The second retry reused the classification and exposure results and received another HTTP 503 on drafting. A cited draft with the recovered exposure remains unverified.

## Run records

- The plan and expected outcomes are in [`gemini_fresh.json`](gemini_fresh.json). The [trial runner](run_gemini_fresh.py) uses the normal live workflow.
- Local first run and retries are under `.cache/gemini-fresh/`, `.cache/gemini-fresh-retry/`, and `.cache/gemini-fresh-retry-2/`. Each contains `results.json` and raw per-item outputs under `runs/live/`. These directories are ignored by Git.
