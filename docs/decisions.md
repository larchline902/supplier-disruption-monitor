# Decisions

Agreed 27 Oct 2026. These are settled: build on them without asking again. New decisions of the same kind go to Fyodor and are added here.

## 1. Event types (triage)
`is_relevant = false` for noise, otherwise one of:

| Type | Covers |
|---|---|
| `site_incident` | fire, explosion, accident at a plant |
| `natural_hazard` | storm, flood, earthquake, power grid failure |
| `logistics` | canal or port blockage, attacks on shipping, rerouting |
| `trade_policy` | export controls, tariffs, sanctions |
| `labour` | strike, lockout |
| `financial` | insolvency, takeover, plant closure |
| `cyber` | cyberattack, IT outage |
| `other` | anything else relevant |

## 2. Severity scale (1 to 5, by impact on us)
1. Noise or no plausible effect on our supply.
2. Watch: event near a supplier, no output loss reported.
3. Likely delay: output or transport reduced, inventory should cover it.
4. Likely shortage: outage longer than inventory cover for some part.
5. Critical: sole-source part stopped, production of a product at risk.

## 3. Disruptions in the replay
All five. Sudden shocks are scored by time to alert, slow-building ones by warning time.

| ID | Disruption | Kind | KPI |
|---|---|---|---|
| D1 | Renesas Naka fab fire, Mar 2021 | sudden | time to alert |
| D2 | Suez Canal blockage (Ever Given), Mar 2021 | sudden | time to alert |
| D3 | Texas winter storm, Austin fabs, Feb 2021 | sudden | time to alert |
| D4 | Red Sea attacks on shipping, from Nov 2023 | slow | warning time |
| D5 | China rare-earth export controls, from Apr 2025 | slow | warning time |

## 4. Company data
`data/company/` is agreed as is (v1.0), including the servo motor line. Values change only with Fyodor's approval. Sites with `verified = no` or `partial` still need a source check; that does not block work.

## 5. Exposure rules
"Exposure rules v0" in `docs/data.md` are adopted: revenue at risk = annual revenue / 365 x days the outage exceeds inventory cover.

## 6. Models
- Provider: Anthropic. Key in `ANTHROPIC_API_KEY`. No OpenAI key is available.
- `anthropic:claude-haiku-5-5` for triage, linking and the exposure agent (high volume, cheap).
- `anthropic:claude-sonnet-5-5` for the mitigation note.
- Embeddings: Anthropic has none. Use the local open model `all-MiniLM-L6-v2` (named in the L3 slides as the open-source option), run on CPU with `fastembed`. Add `fastembed` when the retrieval module is built.
- Retrieval: vector search plus BM25, merged with Reciprocal Rank Fusion.

## 7. Roles
Names from Fyodor on 28 Oct 2026; the group is three since then (five before), redone 31 Oct. The split is a proposal; swap freely and update this table, `docs/plan.md` and `docs/brief.md`.

| Role | Owner |
|---|---|
| Product and evaluation lead (framing, KPIs, test set, evaluation, presentation) | Fyodor Batchkala |
| Data and use-case lead (corpus, ground truth, labels, value, adoption) | Elina Teplygina |
| System and demo lead (retrieval, agent and tools, MCP, app, demo, video) | Tomas Pinto Ferreira Dias |

## 8. Definitions (27 Oct 2026)
- Alert: an item with `is_relevant = true`, severity 3 or more, and at least one linked supplier, site or lane ID. One alert per item. Mitigation notes are drafted for alerts only.
- Case: alerts grouped by linked entity; the first alert opens it, later alerts update it (an alert on two open cases merges them), and a recovery item closes it when it covers all the case's open entities, otherwise the case stays open as partly recovered (rule fixed on 28 Oct, see `docs/architecture.md`).
- Time to alert (D1, D2, D3): first alert date on the right entity minus `event_start_date`. Warning time (D4, D5): `official_impact_date` minus first alert date. False alarms: alerts on distractors, per 100 distractors and per disruption window. Cost per item: tokens times price, by model.

## 9. Dev and test split (27 Oct 2026)
dev = D1 + D4; test = D2 + D3 + D5. Look-alike distractors go with the disruption they mimic, the rest half by ID. Tune on dev only; the test split runs once, on the day named in `docs/plan.md`. Labels drafted by a model are `draft` until an independent blind second pass agrees or a third pass settles the difference (`checked`); `verified` means a human checked them.

## 10. Robustness checks (29 Oct 2026)
Three checks after the final run, so that "is it overfitted" and "does the stand-in embedder matter" are answered with numbers (`docs/robustness-plan.md`). Prompts stay frozen at v2.1 and nothing is tuned afterwards; every result is reported as it comes out, misses included; the test split stays closed in its original wording.
- **Blind window, 1 Jul to 30 Nov 2025**, real news the system has never seen, collected and labelled before any model call and pre-registered in commit `fc3735f`: D6, Typhoon Co-May closing Shanghai and Ningbo (sudden, lane, origin ports of L1; 15 items); D7, the Rotterdam lashers' strike (sudden, lane, destination port of L1 and L2; 23 items); BX, 27 near-misses and look-alikes, 12 of them on the Nexperia crisis (Nexperia was NXP's standard products unit until 2017; Talgrat buys no Nexperia part). Ground truth `data/ground_truth/blind.csv`.
- **Expected outcome, fixed before the run:** port items relevant and linked to their lanes, no alert on any BX item, and alerts on D6 or D7 only where an item is labelled 3 or more. By the checked labels that is no alert on D6, four on D7 (D7-009 to D7-012, the strike extended with no end date), none on BX. The labels give D6 `natural_hazard` and D7 `labour` by the guide's physical-cause rule, where the plan had written `logistics`.
- **Paraphrase test:** all 187 corpus items rewritten twice with the same facts (plain, and terse with the name late); the alert decision is compared with the recorded runs.
- **Embedder check:** the dev pipeline rerun with MiniLM; alerts must be identical, the notes are compared.
