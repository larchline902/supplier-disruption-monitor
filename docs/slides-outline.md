# Slide outline (plan 4f)

**13 Nov 2026:** the submission is a 5-minute video, and the kickoff asks for the business case before the technology. The video uses its own 9-slide deck, `docs/slides/video-deck.html` (animated; also as `.pdf` and `.pptx`), with the script in `docs/video-script.md`. The 16 slides below stay as the long version for questions and for 16 Dec if we are selected.

One message per slide, in the order of the storyline in `docs/plan.md`. The deck is `docs/slides/supplier-disruption-monitor.pptx` (built by `docs/slides/build_deck.js`); speaker notes are in the deck. Most numbers are read by the build script from `eval/results/` and `data/runs/dev/alerts.jsonl`; the rest, such as the slide 9 counts and agreement, the slide 8 tool calls, the slide 13 safety count and the dates in the text, are typed into the script, so check them after a rerun.

| # | Section, presenter | Title | Message |
|---|---|---|---|
| 1 | Hook, Fyodor | Supplier disruption monitor | A monitor that reads supplier news and drafts the response, for a person to approve. |
| 2 | Hook, Fyodor | One fire, one export ban, two numbers | The Renesas fire put CHF 19.6m of revenue at risk; the monitor alerted the same day, and on unseen test data it flagged the rare-earth controls 61 days before European lines stopped. |
| 3 | Use case, Elina | The job we automate | Talgrat's supply chain team watches news on 20 suppliers, 22 sites and 3 logistics providers by hand; a missed signal costs weeks of cover. |
| 4 | Use case, Elina | Why this use case won | Group vote 5 of 5 against a procurement quote analyst and a regulation change tracker; value, adoption and data readiness scores written afterwards to explain it. |
| 5 | Demo, Tomas | Demo: the inbox, from the cache | 90 seconds in the inbox: alert, exposure, cited note, approve, a distractor that stays quiet. |
| 6 | Architecture, Tomas | A fixed workflow: the model chooses only where it must | Fixed pipeline; the model chooses only the exposure tool calls and, when switched on, the follow-up search, which was measured on dev and is off (`eval/agentic.md`). Lecture numbers on the boxes. |
| 7 | Architecture, Tomas | Retrieval and citations | Clause chunks, hybrid BM25 and vectors with RRF and a relevance threshold, numbered sources, every citation checked by code. Numbers with MiniLM; the evaluated pipeline ran BM25-led with a stand-in embedder, which MiniLM barely beats here. |
| 8 | Architecture, Tomas | Tools, budgets and MCP | Four narrow read-only tools, a request budget per run, the same tools over MCP with identical alerts apart from token and timing fields. |
| 9 | Evaluation, Fyodor | Evaluation set first, test split once | 187 real news items, labels checked by a blind second model pass before any tuning; test split run once. |
| 10 | Evaluation, Fyodor | Climbing the adaptation ladder | Ablation: zero-shot, few-shot, company facts, tuned prompt; retrieval lifts note quality as scored by the Sonnet judge. LoRA on a 135M model: F1 0.75 on dev, below always relevant; we stop at prompting plus retrieval. |
| 11 | Evaluation, Fyodor | On unseen test data: no false alarms, 61 days of warning | Time to alert, warning time per disruption, false alarms, cost per item, dev against test. Under the table, two checks done after the freeze: a pre-registered blind window of autumn-2025 news and the corpus rewritten in new words (`eval/robustness.md`). |
| 12 | Value, Elina | What the warning is worth | Warning days times revenue per day at risk, against API spend and analyst minutes. |
| 13 | Safety, Tomas | It drafts, a person approves | 10 of 10 adversarial cases held, 9 never used for tuning; approval gate, audit trail, budget trips. |
| 14 | Limitations, Elina | What we did not solve | Static supply base, summaries not full texts, labels checked by a model, single-vendor judge, the embedder difference as measured, the lane linker that knows chokepoints but not port names, outage read from early news. |
| 15 | Adoption, Elina | What a company needs to deploy it | News feed, supplier master data, contracts as clause documents, a named approver. |
| 16 | Close, Fyodor | It drafts. A person approves. | Early, precise, cited, cheap, and never acting alone. |
