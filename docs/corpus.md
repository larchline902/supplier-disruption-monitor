# News corpus

`data/corpus/items.jsonl`, one JSON object per line, one line per news item. The corpus is a replay of real past news. No full article texts in the repository: `summary` is written in our own words, at most 80 words, and must contain the facts a reader needs to label the item (who, where, what, when, how long).

## Fields
| Field | Type | Rule |
|---|---|---|
| `id` | string | `D1-003`, `DX-017` (DX for distractors). Zero-padded, unique. |
| `date` | ISO date | Publication date. Items are replayed in this order. |
| `source` | string | Outlet as named, for example Reuters, BusinessWire, Lloyd's List. |
| `url` | string | Link to the story as found. |
| `headline` | string | As published, trimmed. |
| `summary` | string | Our own words, at most 80 words. |
| `disruption_id` | string | D1 to D5 or `distractor`. |
| `labels` | object or null | The fields in `docs/labelling-guide.md`. Null until labelled. |
| `label_status` | string | `draft` (first pass by a model), `checked` (an independent second pass agrees or a third pass settled it, see `docs/plan.md` 2c and 5e) or `verified` (checked by a human). Metrics are reported on checked or verified labels. |
| `notes` | string | Optional. Source caveats, labelling doubts. |

## Targets
- 20 to 30 items per disruption (floor 15), spread over its timeline, including early signals, confirmations, impact reports and recovery.
- At least 40 distractors (floor 30) in two kinds: look-alikes (same companies or places, no supply effect, such as product launches, earnings, a record quarter at the Suez Canal) and near-misses (a real disruption at a company we do not buy from, such as a fire at a different fab).
- Every item has a real URL. Items from `data/ground_truth/timelines.md` are the seed; the rest come from web search.

## Splits
`data/corpus/splits.json` holds `dev` and `test` lists of IDs. It also holds `lookalike_of`, which maps each look-alike distractor to the disruption it mimics; `sdm.corpus.make_splits` rebuilds the file from the items and that map. Prompts are tuned on `dev` only; `test` is scored once at the end, by Fyodor, and `replay.py` refuses the test split otherwise. Split by disruption, not by item, so each split has a sudden and a slow disruption: dev = D1 (sudden, site) + D4 (slow, lane); test = D2 (sudden, lane) + D3 (sudden, site) + D5 (slow, commodity). Look-alike distractors go with the disruption they mimic; the rest split in half by ID.
