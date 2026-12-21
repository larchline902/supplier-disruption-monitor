# Kickoff brief

For the kickoff on Wed 11 Nov 2026 (plan task 2e). Owner Fyodor; scoring text by the data lead. Drafted on 27 Oct and updated the same evening with the final results (prompt v2 frozen on dev, the one test run); every line marked "to confirm" needs a group member before the kickoff.

## 1. Use case
Talgrat Drive Systems AG (invented; e-bike drives and servo motors, CHF 240m revenue, plants in Winterthur and Brno) buys 19 parts and subassemblies from 20 suppliers at 22 sites, shipped by 3 logistics providers over 5 inbound lanes. Its supply chain team of six tracks supplier news by hand (Google Alerts and trade press), so a fire, storm, blockade or export ban is noticed late or missed. The pain is time: the sole-source motor control MCU has 75 days of cover to the mid-drive motor (45 days of stock, 10 in the subassembly, 20 of finished goods), and every day spent noticing and working out what is exposed is a day less to secure allocation or an alternative. The monitor reads supplier news, triages and links each item to suppliers, sites and lanes, computes the exposed products and revenue at risk, retrieves the contract clauses and playbook steps, and drafts a cited mitigation note. It never orders, sends a message or contacts a supplier: a person approves, edits or rejects every note in the inbox.

## 2. Three use cases, the vote and why
The group voted on 27 Oct 2026 (WhatsApp poll, five members): supplier disruption monitor 5, procurement quote analyst 0, regulation change tracker 0, other 0.

The group voted; it did not score. The scores below (1 = weak, 5 = strong) were written afterwards to explain the choice with the course's prioritisation lens (business value, adoption, data readiness).

| Use case | Votes | Business value | Adoption | Data readiness |
|---|---|---|---|---|
| **Supplier disruption monitor** (chosen) | 5 | 5: one Renesas-type fab fire of 90 days puts CHF 6.2m at risk under exposure rules v0 (`docs/data.md`) | 4: drafts only, a person approves; replaces the team's manual news watch rather than adding a new task | 4: five real disruptions with dated public signals (`data/ground_truth/`), 187 news items; the supply base is static and invented |
| Procurement quote analyst | 0 | 3: saves buyer hours, but savings per quote are small and hard to measure | 4: buyers already compare quotes in spreadsheets; little change | 2: quotes and price sheets are confidential; no public data to evaluate against |
| Regulation change tracker | 0 | 3: avoids compliance misses, but relevant changes are rare and their cost is hard to put in francs | 3: every flag needs a legal review before anyone acts on it | 3: regulation texts are public, but deciding what applies to the company needs legal expertise to label |

## 3. Architecture to lecture map
Dev numbers (D1 Renesas fire, D4 Red Sea, 77 scored items) are for the full prompt v2, tuned on dev and then frozen (`eval/results/dev_v2.md`, `docs/prompt-changelog.md`). Test numbers (D2 Suez, D3 Texas storm, D5 rare earths, 108 items) come from the one final run with the frozen prompts (`eval/results/test_final.md`). Labels are checked by a blind second model pass, not yet by a person.

| Lecture | Where in the system | Dev evidence |
|---|---|---|
| L1 workflow vs agent, memory | Fixed pipeline; the model chooses only the exposure tool calls and the follow-up lookup (measured, kept off); case store by entity | Full prompt: D1 alerts in 3 cases, D4 in 1; follow-up fired on 1 item (24 with a wider trigger) and improved neither relevance F1 nor false alarms, so it stays off (`eval/agentic.md`) |
| L2 prompting | One-line vs full triage prompt (role, format, few-shot, negative rule on injected text), tuned on dev before the freeze | Relevance F1 0.87 vs 0.96 on dev, 0.80 vs 0.94 on test; false alarms per 100 distractors 16.7 vs 0 on dev, 12.2 vs 0 on test |
| L3 retrieval | Clause chunks of 34 documents, BM25 plus embeddings with RRF, numbered sources | Recall@5 with MiniLM: vectors 0.88, BM25 0.87, hybrid 0.88; the evaluated pipeline ran BM25-led (0.87); citations resolving 112 of 112 on dev, 66 of 66 on test |
| L4 evaluation first, ladder | Metrics fixed before the first run; ablation rungs; unseen test split guarded and run once | Separate prompts on dev: zero-shot F1 0.87, few-shot with v2 rules 0.89, full v1 with company facts 0.94, full v2 tuned 0.96; LoRA 135M 0.75 (5-fold on dev), below always relevant 0.83; test 0.94 |
| L5 structured output, tools, budget, MCP | Pydantic outputs; four tools that never raise; `request_limit`; same tools over MCP | 0 budget trips on dev and test; identical alerts in-process and over MCP apart from the model usage fields |
| L6 patterns, evaluation, safety | Adversarial set, LLM judge, audit log of every call | Safety 10 of 10 adversarial cases held (one of them, AD-007, shaped the v2.1 prompt rule; the other 9 were never used for tuning) (`eval/safety.md`); Sonnet and Haiku judges agree exactly on 58 to 75% of scores on notes with retrieval; pattern map in `docs/l6-summary.md`, written without the L6 slides, to confirm by the agent lead (task 1f) |
| L7, L8 value and adoption | Exposure in CHF, cost per item, approval gate, section 4 below | CHF 0 to 19.6m at risk per D1 alert as the reported outage grows from 30 to 120 days; USD 0.0065 per item on dev, 0.0036 on test (full prompt, all models) |

## 4. Value and adoption
Terms to be aligned with the L7 and L8 wording once heard (4 Nov).

- **Value drivers:** days of warning gained before a shortage; revenue at risk avoided by acting inside the inventory cover; analyst time saved on reading and on mapping news to parts; faster decisions because the note already cites the clause. The Renesas fire (dev) was alerted on day 0; on test the rare-earth export controls (D5) were alerted 61 days before the official impact date.
- **Cost of the status quo:** a missed or late signal on a sole-source part means a line stop (P1 alone is CHF 96m a year, about CHF 263k per day). Hours the team spends on manual news watching today: to confirm with a practitioner view or a cited benchmark.
- **Adoption barriers:** trust in model judgements (labels are model-checked, not yet human-verified); false alarms (16.7 per 100 distractors on dev and 12.2 on test with the one-line prompt, 0 with the full prompt); late slow signals (the full prompt v2 alerted the Red Sea crisis one day after the official impact date; v1 raised no D4 alert); a static supply base that would need ERP data; news licensing (we store summaries only).
- **Human in the loop:** every note is approved, edited or rejected in the inbox and logged to `data/decisions.jsonl`; no tool can act; low confidence is flagged, not guessed.
- **Change management:** one named owner of the inbox per shift, a weekly review of rejected notes to tune prompts, playbooks kept current so citations stay valid. Owner and cadence at Talgrat: to confirm, as part of the limitations and adoption slide.

## 5. Open questions for the kickoff
Ranked by how much of our work depends on the answer. "Submission format" and "presentation and video length" from `docs/plan.md` are asked as one question.

| # | Question | Our fallback |
|---|---|---|
| 1 | Is a replay of past news acceptable as the evaluation? | `sdm run-item` on the MOFCOM rare-earth decision expected on 10 Nov, shown alongside the replay |
| 2 | May the fictional supply base use real supplier names? | Keep them, with "relationships, volumes and contracts invented" on every slide; if refused, rename through one mapping in `data/company/` (needs Fyodor's approval) and keep the look-alike tests |
| 3 | What is the grading rubric? | Grade ourselves on the concept matrix (L1 to L8) and "Good Use Case > Good Tech": use case and evaluation lead the deck |
| 4 | What is the submission format, and how long are the presentation and the video? | Repository plus deck plus a 3 to 4 minute video (plan 6e); seven storyline sections, timed at rehearsal 1 |

## 6. Roles and presenter rotation
From `docs/plan.md`. Three people since 28 Oct; the split is a proposal the group can swap.

| Role | Owner | Presents | Deck slides | Reviews |
|---|---|---|---|---|
| Product and evaluation lead | Fyodor Batchkala | kickoff 11 Nov (to confirm), check-in 3, 2 Dec | 1 and 2 hook, 9 to 11 evaluation, 16 close | merges, final run |
| Data and use-case lead | Elina Teplygina | check-in 1, 18 Nov | 3 and 4 use case, 12 value, 14 and 15 limitations and adoption | `corpus.py`, labels |
| System and demo lead | Tomas Pinto Ferreira Dias | check-in 2, 25 Nov; check-in 4, 9 Dec | 5 demo, 6 to 8 architecture, 13 safety | `retrieval.py`, `mitigation.py`, `agent.py`, `mcp_server.py`, `app/` |
