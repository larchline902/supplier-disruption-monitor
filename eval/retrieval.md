# Retrieval evaluation

30 query-to-clause pairs written from the documents in `data/docs/` (34 documents, 537 chunks), in `eval/retrieval_pairs.jsonl`. Recall@5: share of a query's relevant clauses in the top 5. MRR: mean of 1 / rank of the first relevant clause (0 if none in the top 5). Superseded clauses count as wrong answers.

Embedder: `fastembed:sentence-transformers/all-MiniLM-L6-v2`, run on 28 Oct 2026 on a laptop (the build environment could not download it).

**What the evaluated pipeline used.** Every note on dev and in the final test run was drafted with the hash stand-in embedder and `min_cosine` 0.50. At that threshold the stand-in vectors almost never pass, so BM25 did the work: recall@5 0.87, MRR 0.72 (`eval/retrieval_hash.md`). With MiniLM the same hybrid reaches 0.88 and 0.74, so semantic vectors add little on this corpus. The pipeline was kept as evaluated, because the test split is closed; `Retriever.from_docs(embedder="fastembed")` switches it to MiniLM.

| Mode | Recall@5 | MRR |
|---|---|---|
| vector | 0.88 | 0.74 |
| bm25 | 0.87 | 0.72 |
| hybrid | 0.88 | 0.74 |
| hybrid, min_cosine 0.50 | 0.87 | 0.74 |

## Relevance threshold (hybrid, `min_cosine`)

The threshold applies to the vector ranker: a chunk below it gets no vector rank. It can still come in through BM25, which only ranks chunks that hold a query word.

| min_cosine | Recall@5 | MRR | Mean hits returned | Precision of returned hits |
|---|---|---|---|---|
| none | 0.88 | 0.74 | 5.0 | 0.19 |
| 0.00 | 0.88 | 0.74 | 5.0 | 0.19 |
| 0.05 | 0.88 | 0.74 | 5.0 | 0.19 |
| 0.10 | 0.88 | 0.74 | 5.0 | 0.19 |
| 0.15 | 0.88 | 0.74 | 5.0 | 0.19 |
| 0.20 | 0.88 | 0.74 | 5.0 | 0.19 |
| 0.25 | 0.88 | 0.74 | 5.0 | 0.19 |
| 0.30 | 0.88 | 0.74 | 5.0 | 0.19 |
| 0.35 | 0.88 | 0.74 | 5.0 | 0.19 |
| 0.40 | 0.88 | 0.76 | 5.0 | 0.19 |
| 0.50 | 0.87 | 0.74 | 5.0 | 0.18 |

Chosen: `min_cosine = 0.50`, the highest threshold that keeps hybrid recall@5 within 0.02 of no threshold.

## Misses (hybrid, no threshold)

| Query | Relevant | Top 5 |
|---|---|---|
| Vacuumschmelze reserved capacity for mid-drive magnets | C-S09-FC-2 | C-PF-DS-6, CT-S09-preamble, C-S09-NT-1, C-S09-FC-3, C-S09-SC-1 |
| what to do after a fire at a supplier plant | C-PB-SI-1, C-PB-SI-2, C-PB-SI-3 | C-S08-AL-3, C-PB-SI-3, C-S19-AL-3, C-S19-FC-2, C-S07-AL-3 |
| end-use statement for an export licence | C-PB-TP-4 | C-S05-EX-1, C-S07-EX-1, C-PF-DS-9, C-S05-EX-2, C-S06-EX-1 |
| normal safety stock target for magnet parts | C-PF-SS-4 | C-PF-SS-1, PF-SS-preamble, C-PF-SS-16, C-PF-DS-10, C-PF-SS-17 |
