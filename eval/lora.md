# LoRA rung on dev (plan 5d)

Dev split only. The test split is closed after the one final run, so no test item is trained on or predicted. Labels `checked`. Script: `eval/lora/lora_cv.py`; per-item results: `eval/lora/lora_dev_cv.json`.

## Method

- Model and setup from the course lab (lecture-3-finetuning, `llm_lab.py`): SmolLM2-135M-Instruct at the lab's pinned revision, LoRA rank 4 on `q_proj` and `v_proj`, alpha 8, no dropout, 230,400 trainable weights, base frozen. AdamW, learning rate 6e-4, batch size 1, 4 epochs, loss on the answer tokens only. Lab defaults, not tuned on these folds.
- Input: a short system prompt (the relevance rule and the 8 event types) and the item's headline and summary. No company facts. Answer: two lines, `relevant: yes|no` and `event_type: <type>|none`. Greedy decoding; an answer that does not parse would count as not relevant (none did).
- Items: the 77 scored dev items of the Haiku v2 result file. The 2 few-shot items of the full prompt (D1-002, D4-002) are left out of every metric, as in `eval/metrics.py`, and added to every training fold.
- 5-fold cross-validation, stratified by `is_relevant`, seed 0: train on 4 folds (63 or 64 items), predict the held-out fold (15 or 16 items: 11 relevant), repeat. Pooled numbers are over all 77 held-out predictions.
- Metrics as in `eval/README.md`: relevance precision, recall, F1 over all items; event-type accuracy over gold-relevant items, a "not relevant" answer counting as wrong. Haiku numbers are recomputed from the committed per-item predictions in `eval/results/triage_full_claude-haiku-5-5_2026-10-27-v2.json` (prompt v2, frozen), on the same items and folds.

## Results

Pooled, 77 dev items (55 relevant):

| System | Precision | Recall | Relevance F1 | Event type acc. |
|---|---|---|---|---|
| LoRA, SmolLM2-135M, 5-fold CV | 0.72 | 0.78 | 0.75 | 65% (36 of 55) |
| Haiku 5.5, prompt v2 | 0.95 | 0.98 | 0.96 | 98% (54 of 55) |
| Reference: always "yes, logistics" | 0.71 | 1.00 | 0.83 | 51% (28 of 55) |

Per fold (LoRA / Haiku):

| Fold | Items | Precision | Recall | Relevance F1 | Event type acc. |
|---|---|---|---|---|---|
| 0 | 16 | 0.69 / 1.00 | 1.00 / 1.00 | 0.81 / 1.00 | 91% / 100% |
| 1 | 16 | 0.64 / 0.92 | 0.64 / 1.00 | 0.64 / 0.96 | 45% / 100% |
| 2 | 15 | 0.73 / 0.91 | 1.00 / 0.91 | 0.85 / 0.91 | 91% / 91% |
| 3 | 15 | 1.00 / 0.92 | 0.36 / 1.00 | 0.53 / 0.96 | 36% / 100% |
| 4 | 15 | 0.71 / 1.00 | 0.91 / 1.00 | 0.80 / 1.00 | 64% / 100% |

Cost on an Apple M1 Mac (16 GB, CPU, 4 threads):

| | LoRA | Haiku |
|---|---|---|
| Training | 467 s for 5 folds (91 to 96 s per fold); 8.6 min wall time including inference | none |
| Adapter size | 0.94 MB per fold (`adapter_model.safetensors`, fp32) | n/a |
| Inference per item | 0.39 s, local, about 10 output tokens | 3.9 s recorded API latency, full structured triage (about 650 output tokens), USD 0.00088 |

What the LoRA model learned: the answer format (0 invalid outputs) and part of the event type (when it says relevant, the type is right in 36 of 43 cases). It did not learn relevance. It says "no" to 5 of 22 irrelevant items and to 12 of 55 relevant items, the same rate (23% and 22%), so its relevance answer carries no information; in two folds it says "yes" to every item. Its F1 is below the always-yes reference, and it swings from 0.53 to 0.85 between folds.

## What it means for the ladder

The fine-tuning rung does not pay here: with 64 training items and no company facts in the input, a 135M model cannot learn which news touches Talgrat's suppliers, while the prompt rung gives Haiku those facts directly (Haiku without company facts was 0.89). The prompt with company facts stays the smallest useful intervention; a fairer fine-tuning test would need several hundred labelled items, the company facts in the input and a larger base model.

Limits: 77 items and 5 folds, so the per-fold numbers move by one or two items. The Haiku prompt was tuned on these dev items, so its dev number is optimistic too (it scored 0.94 on test). The LoRA settings are the lab's and were not tuned; tuning them on the same folds would have made the LoRA number optimistic in the same way.

## Reproduce

From the repo root, with internet for the first model download (about 260 MB from huggingface.co):

```
uv run --python 3.12 eval/lora/lora_cv.py
```

It rewrites `eval/lora/lora_dev_cv.json` and prints the pooled table. No API key and no API calls. See `eval/lora/README.md` for options.
