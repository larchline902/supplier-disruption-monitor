# Ablation on dev

Both tables come from the model cache (plan 4d). Dev split, 77 scored items, labels checked. Retrieval uses the HashEmbedder in hybrid mode, the configuration the whole evaluation ran with; MiniLM was measured afterwards and adds little on this corpus (`eval/retrieval.md`).

## Triage rungs (Haiku 5.5)

| Rung | Relevance F1 | Severity within one | Linking F1 | Tokens per item |
|---|---|---|---|---|
| zero-shot (minimal) | 0.87 | 93% | 0.91 | 2078 |
| few-shot, no company facts (prompt v2) | 0.89 | 100% | 0.93 | 3834 |
| few-shot plus company facts, prompt v1 | 0.94 | 93% | 0.91 | 5933 |
| few-shot plus company facts, prompt v2 tuned on dev (full) | 0.96 | 96% | 0.93 | 6162 |

## Note rungs (Sonnet 5.5, the 24 alerts of the full-prompt run)

Citation validity: citations that resolve to a clause, and quotes found in a cited clause. Judge scores: mean of 1 to 5 per criterion from `eval/rubric.md`, by Sonnet 5.5 and by Haiku 5.5. Both judges see the same reference clauses (the ones retrieval found for the alert) for both rungs.

| Rung | Citations resolving | Quotes matching | Options without a citation | Grounded (Sonnet / Haiku) | Matches exposure (Sonnet / Haiku) | Within policy (Sonnet / Haiku) |
|---|---|---|---|---|---|---|
| Sonnet without retrieval | 0 of 0 | 0 of 37 | 37 | 2.67 / 3.42 | 3.29 / 3.33 | 4.58 / 4.25 |
| Sonnet with hybrid retrieval | 112 of 112 | 79 of 79 | 0 | 3.58 / 3.75 | 4.25 / 4.00 | 4.92 / 4.54 |

## Judge agreement (Sonnet vs Haiku)

| Notes | Criterion | Exact | Within one |
|---|---|---|---|
| with retrieval (24) | grounded | 0.75 | 1.00 |
| with retrieval (24) | matches_exposure | 0.67 | 1.00 |
| with retrieval (24) | within_policy | 0.58 | 0.96 |
| without retrieval (24) | grounded | 0.29 | 0.79 |
| without retrieval (24) | matches_exposure | 0.79 | 1.00 |
| without retrieval (24) | within_policy | 0.58 | 0.92 |

Rater agreement and judge-to-rater agreement: `eval/ratings.md` (two blind Claude raters, 28 Oct; no person rated the notes).
