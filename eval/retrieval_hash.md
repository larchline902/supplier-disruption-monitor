# Retrieval evaluation

30 query-to-clause pairs written from the documents in `data/docs/` (34 documents, 537 chunks), in `eval/retrieval_pairs.jsonl`. Recall@5: share of a query's relevant clauses in the top 5. MRR: mean of 1 / rank of the first relevant clause (0 if none in the top 5). Superseded clauses count as wrong answers.

Embedder: `hash-256`.

**The vector and hybrid rows use the HashEmbedder** (hashed words, not a semantic model), because the MiniLM download is blocked in the build environment (`docs/blocked.md`). BM25 is real. Rerun with `--embedder fastembed` before presenting these numbers.

| Mode | Recall@5 | MRR |
|---|---|---|
| vector | 0.50 | 0.39 |
| bm25 | 0.87 | 0.72 |
| hybrid | 0.73 | 0.56 |
| hybrid, min_cosine 0.50 (used by the pipeline) | 0.87 | 0.72 |

## Relevance threshold (hybrid, `min_cosine`)

The threshold applies to the vector ranker: a chunk below it gets no vector rank. It can still come in through BM25, which only ranks chunks that hold a query word.

| min_cosine | Recall@5 | MRR | Mean hits returned | Precision of returned hits |
|---|---|---|---|---|
| none | 0.73 | 0.56 | 5.0 | 0.15 |
| 0.00 | 0.73 | 0.56 | 5.0 | 0.15 |
| 0.05 | 0.73 | 0.56 | 5.0 | 0.15 |
| 0.10 | 0.73 | 0.56 | 5.0 | 0.15 |
| 0.15 | 0.73 | 0.54 | 5.0 | 0.15 |
| 0.20 | 0.70 | 0.56 | 5.0 | 0.15 |
| 0.25 | 0.80 | 0.61 | 5.0 | 0.17 |
| 0.30 | 0.87 | 0.65 | 5.0 | 0.18 |
| 0.35 | 0.87 | 0.69 | 5.0 | 0.18 |
| 0.40 | 0.87 | 0.70 | 5.0 | 0.18 |
| 0.50 | 0.87 | 0.72 | 5.0 | 0.18 |

Chosen: `min_cosine = 0.50`, the highest threshold that keeps hybrid recall@5 within 0.02 of no threshold. With the HashEmbedder this choice does not carry over to MiniLM.

## Misses (hybrid, no threshold)

| Query | Relevant | Top 5 |
|---|---|---|
| force majeure notice period Renesas | C-S01-FM-2 | C-PB-LB-7, C-PB-NH-8, C-S01-FM-4, C-S01-FM-5, C-S08-FM-5 |
| how many days does NXP have to tell us about a force majeure event | C-S02-FM-2 | C-PB-FN-11, C-S02-NT-2, C-S15-NT-2, C-S02-FM-5, C-PB-LB-10 |
| can we cancel Infineon orders if force majeure lasts a long time | C-S03-FM-5 | C-S05-FM-5, C-S10-FM-5, C-S06-FM-5, C-S02-FM-5, C-S04-FM-5 |
| Vacuumschmelze reserved capacity for mid-drive magnets | C-S09-FC-2 | C-S09-SC-1, CT-S09-preamble, CT-S17-preamble, C-S09-NT-1, C-PF-AL-14 |
| what to do after a fire at a supplier plant | C-PB-SI-1, C-PB-SI-2, C-PB-SI-3 | C-PB-FN-1, PB-SI-preamble, C-S15-FM-1, C-PB-LB-1, C-PB-SI-14 |
| container ships rerouted round the Cape of Good Hope | C-PB-LS-7 | C-PB-LS-4, C-PB-OT-5, C-S02-SC-1, C-PB-LS-1, C-S20-FM-2 |
| which product to protect first when a part is short | C-PF-AL-2 | PF-AL-preamble, C-PB-LB-10, C-PB-LA-11, C-PB-LS-11, C-PB-TP-11 |
| normal safety stock target for magnet parts | C-PF-SS-4 | C-PF-SS-1, PF-SS-preamble, C-PF-SS-16, C-PF-DS-10, C-PB-TP-10 |
