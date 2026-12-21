# LoRA rung (plan 5d), dev only

Files, meant for `eval/lora/` in the repo:

- `lora_cv.py`: trains and scores a LoRA adapter on SmolLM2-135M-Instruct with 5-fold cross-validation over the checked dev items, and scores Haiku (prompt v2) on the same items from the committed result file.
- `lora_dev_cv.json`: the result of the run reported in `lora.md` (config, per-fold numbers, per-item predictions; no item text).
- `lora.md`: method, results, what they mean.

## Run

From the repo root:

```
uv run --python 3.12 eval/lora/lora_cv.py
```

The script declares its own dependencies (PEP 723: torch 2.14.1, transformers 4.57.6, peft 0.21.2, the versions in the lab's `uv.lock`), so uv builds a separate environment and the repo's `pyproject.toml` is not touched. The first run downloads the model, about 260 MB, from huggingface.co into the Hugging Face cache, and uv installs torch and the other packages (several hundred MB more). No API key; no API calls.

It reads only `data/corpus/items.jsonl`, `data/corpus/splits.json` and `eval/results/triage_full_claude-haiku-5-5_2026-10-27-v2.json`. It keeps only dev items from `items.jsonl` and asserts that none of them is a test item, so no test item is ever trained on or predicted. Adapters go to a temporary folder and are deleted at the end (`--adapters DIR` keeps them; do not commit them).

Options: `--epochs` (default 4, the lab's), `--lr` (6e-4), `--seed` (0), `--device cpu|mps` (cpu), `--threads` (4), `--only-fold K` for a quick check, `--out` for the result file (default `lora_dev_cv.json` next to the script).

Runtime on an Apple M1 Mac (16 GB, CPU, 4 threads): about 9 minutes for all five folds (7.8 of them training). Everything is seeded; a rerun of one fold on CPU reproduced its training loss exactly.
