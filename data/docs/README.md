# Playbooks, contracts and policies

Invented documents for retrieval, in the format of `docs/documents.md`. No real contract text. Numbers (lead times, inventory days, alternatives, qualification weeks) follow `data/company/`.

| Kind | Files | Clause IDs |
|---|---|---|
| Contracts, one per supplier with a part | `ct-s01.md` to `ct-s20.md` | `C-S01-FM-2` |
| Outdated contract versions (superseded) | `ct-s01-2018.md`, `ct-s12-2018.md` | same IDs as the current version |
| Playbooks, one per event type | `pb-si.md` site incident, `pb-nh.md` natural hazard, `pb-ls.md` and `pb-la.md` logistics on sea and on air or road (near-duplicates), `pb-tp.md` trade policy, `pb-lb.md` labour, `pb-fn.md` financial, `pb-cy.md` cyber, `pb-ot.md` other | `C-PB-SI-3` |
| Policies per part family | `pf-ss.md` safety stock, `pf-al.md` allocation, `pf-ds.md` dual sourcing | `C-PF-DS-4` |

Build the search index with `uv run python scripts/build_index.py` (downloads the MiniLM model once; the committed index is in `data/index/`).
