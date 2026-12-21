# Evaluation v2 on dev, MiniLM against the hash stand-in

Dev split, 77 scored items, full prompt v2.1. The same pipeline twice: retrieval with the HashEmbedder (the recorded run, `data/runs/dev`) and with MiniLM (`all-MiniLM-L6-v2` via fastembed, `data/runs/dev_minilm`), each with its own relevance threshold (`eval/retrieval.md`). Retrieval only feeds the notes, so the alerts are identical (checked by the runner); what can differ is the notes. The test split stays closed: no MiniLM run on test, because the test split runs once.

| Metric | hash (recorded) | MiniLM |
|---|---|---|
| Relevance F1 | 0.96 | 0.96 |
| Alerts | 24 | 24 |
| Notes drafted | 24 | 24 |
| Citations resolving | 112 of 112 | 119 of 119 |
| Quotes matching | 79 of 79 | 79 of 81 |
| Judge sonnet, grounded (1 to 5) | 3.62 | 3.67 |
| Judge sonnet, matches exposure (1 to 5) | 4.25 | 4.50 |
| Judge sonnet, within policy (1 to 5) | 4.96 | 4.96 |
| Judge haiku, grounded (1 to 5) | 3.79 | 3.62 |
| Judge haiku, matches exposure (1 to 5) | 4.00 | 3.92 |
| Judge haiku, within policy (1 to 5) | 4.42 | 4.25 |

Notes citing the same clause set under both embedders: 11 of 24 (46%); different: D1-002, D1-004, D1-005, D1-006, D1-007, D1-008, D1-012, D1-013, D1-014, D1-017, D1-021, D1-022, D4-002.
