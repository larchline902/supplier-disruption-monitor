# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = [
#   "torch==2.14.1",
#   "transformers==4.57.6",
#   "peft==0.21.2",
# ]
# ///
"""LoRA rung of the adaptation ladder, on dev only, with 5-fold cross-validation.

Setup from the course lab (github.com/Agentic-Systems-Lab/lecture-3-finetuning, llm_lab.py):
SmolLM2-135M-Instruct at a pinned revision, rank-4 LoRA on q_proj and v_proj, alpha 8, no dropout,
AdamW at 6e-4, batch size 1, 4 epochs, loss on the assistant tokens only, greedy decoding.

Task: headline + summary in, two short lines out: "relevant: yes|no" and "event_type: <type>|none".
Items: the checked dev items. The items scored are exactly the ones in the committed Haiku result
file (the two few-shot items of the full prompt are left out of every metric, as in eval/metrics.py);
those two are added to every training fold, never predicted. Test items are dropped on load and never used.

Run from the repo root (first run downloads about 260 MB of model weights from huggingface.co):
    uv run --python 3.12 eval/lora/lora_cv.py
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import tempfile
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = "HuggingFaceTB/SmolLM2-135M-Instruct"
MODEL_REVISION = "12fd25f77366fa6b3b4b768ec3050bf629380bac"  # same pin as the lab
EVENT_TYPES = ("site_incident", "natural_hazard", "logistics", "trade_policy",
               "labour", "financial", "cyber", "other")
SYSTEM = (
    "You triage supplier news for Talgrat, a manufacturer. An item is relevant only if it reports "
    "something that could change the supply of a part Talgrat buys: through one of its suppliers, "
    "a supplier site, a commodity it buys or an inbound shipping lane. Opinion, market commentary, "
    "earnings, product launches and events at companies Talgrat does not buy from are not relevant. "
    "Answer with two lines: 'relevant: yes' or 'relevant: no', then 'event_type: ' followed by one of "
    + ", ".join(EVENT_TYPES) + ", or none when not relevant."
)
HAIKU_FILE = "eval/results/triage_full_claude-haiku-5-5_2026-10-27-v2.json"


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def load_dev(repo: Path, haiku: dict) -> tuple[list[dict], list[dict]]:
    """Return (scored items, few-shot items), both dev and checked. Test items are dropped."""
    splits = json.loads((repo / "data/corpus/splits.json").read_text(encoding="utf-8"))
    dev, test = set(splits["dev"]), set(splits["test"])
    assert not dev & test, "dev and test overlap"
    items = {row["id"]: row for row in read_jsonl(repo / "data/corpus/items.jsonl")
             if row["id"] in dev and row.get("label_status") == "checked"}
    scored_ids = [row["item_id"] for row in haiku["items"]]
    few_shot_ids = list(haiku["excluded_few_shot"])
    assert haiku["split"] == "dev" and not (set(scored_ids) | set(few_shot_ids)) & test
    assert set(scored_ids) | set(few_shot_ids) == set(items), "Haiku items differ from checked dev"
    return [items[i] for i in scored_ids], [items[i] for i in few_shot_ids]


def stratified_folds(rows: list[dict], k: int, seed: int) -> list[list[dict]]:
    """Deal each class (is_relevant true / false), shuffled with a fixed seed, round robin."""
    folds: list[list[dict]] = [[] for _ in range(k)]
    start = 0
    for flag in (True, False):
        group = sorted((r for r in rows if r["labels"]["is_relevant"] is flag), key=lambda r: r["id"])
        random.Random(seed).shuffle(group)
        for n, row in enumerate(group):
            folds[(start + n) % k].append(row)
        start = (start + len(group)) % k
    return folds


def prompt_of(row: dict) -> str:
    return f"Headline: {row['headline']}\nSummary: {row['summary']}"


def answer_of(row: dict) -> str:
    labels = row["labels"]
    if not labels["is_relevant"]:
        return "relevant: no\nevent_type: none"
    return f"relevant: yes\nevent_type: {labels['event_type']}"


def messages(row: dict) -> list[dict]:
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt_of(row)}]


def encode(tokenizer, row: dict) -> tuple[torch.Tensor, torch.Tensor]:
    """As in the lab: the loss ignores system and user tokens (label -100)."""
    prefix = tokenizer.apply_chat_template(messages(row), tokenize=True, add_generation_prompt=True)
    full = tokenizer.apply_chat_template(
        [*messages(row), {"role": "assistant", "content": answer_of(row)}], tokenize=True)
    assert full[:len(prefix)] == prefix, "chat template changed the prompt prefix"
    return torch.tensor([full]), torch.tensor([[-100] * len(prefix) + full[len(prefix):]])


def parse(text: str) -> tuple[bool, str | None, bool]:
    """(is_relevant, event_type, valid). Unparseable output counts as not relevant, as a flagged
    triage does in eval/metrics.py."""
    rel = re.search(r"relevant:\s*(yes|no)\b", text, re.I)
    if not rel:
        return False, None, False
    if rel.group(1).lower() == "no":
        return False, None, True
    typ = re.search(r"event_type:\s*([a-z_]+)", text, re.I)
    event_type = typ.group(1).lower() if typ else None
    return True, event_type, event_type in EVENT_TYPES


def metrics(rows: list[dict]) -> dict:
    """Same definitions as eval/metrics.py: relevance P/R/F1 over all scored items; event-type
    accuracy over gold-relevant items, a prediction of not relevant counting as wrong."""
    tp = sum(r["pred_relevant"] and r["gold_relevant"] for r in rows)
    fp = sum(r["pred_relevant"] and not r["gold_relevant"] for r in rows)
    fn = sum(not r["pred_relevant"] and r["gold_relevant"] for r in rows)
    p = tp / (tp + fp) if tp + fp else None
    rc = tp / (tp + fn) if tp + fn else None
    f1 = 2 * p * rc / (p + rc) if p and rc else 0.0
    gold = [r for r in rows if r["gold_relevant"]]
    correct = sum(r["pred_relevant"] and r["pred_event_type"] == r["gold_event_type"] for r in gold)
    return {"n": len(rows), "precision": p, "recall": rc, "f1": f1, "tp": tp, "fp": fp, "fn": fn,
            "event_type_accuracy": correct / len(gold) if gold else None, "event_type_n": len(gold)}


def main() -> None:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", type=Path, default=here.parents[1], help="repo root (default: ../..)")
    ap.add_argument("--out", type=Path, default=here / "lora_dev_cv.json", help="result file")
    ap.add_argument("--adapters", type=Path, default=None, help="keep the 5 adapters here (default: temp, deleted)")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--lr", type=float, default=6e-4)
    ap.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    ap.add_argument("--threads", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--only-fold", type=int, default=None, help="smoke test: run one fold")
    args = ap.parse_args()

    torch.set_num_threads(args.threads)
    haiku = json.loads((args.repo / HAIKU_FILE).read_text(encoding="utf-8"))
    scored, few_shot = load_dev(args.repo, haiku)
    folds = stratified_folds(scored, args.folds, args.seed)
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=MODEL_REVISION)
    device = torch.device(args.device)
    tmp = tempfile.TemporaryDirectory()
    adapter_root = args.adapters or Path(tmp.name)

    rows, fold_info = [], []
    for k, held_out in enumerate(folds):
        if args.only_fold is not None and k != args.only_fold:
            continue
        train = [r for j, f in enumerate(folds) if j != k for r in f] + few_shot
        torch.manual_seed(args.seed * 100 + k)
        base = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=MODEL_REVISION)
        model = get_peft_model(base, LoraConfig(
            r=4, lora_alpha=8, lora_dropout=0.0, target_modules=["q_proj", "v_proj"], task_type="CAUSAL_LM"))
        model.to(device)
        data = [tuple(t.to(device) for t in encode(tokenizer, r)) for r in train]
        optim = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=args.lr)

        t0, losses = time.perf_counter(), []
        for epoch in range(1, args.epochs + 1):
            order = list(range(len(data)))
            random.Random(1000 * k + epoch).shuffle(order)
            model.train()
            total = 0.0
            for i in order:
                ids, labels = data[i]
                loss = model(input_ids=ids, attention_mask=torch.ones_like(ids), labels=labels).loss
                loss.backward()
                optim.step()
                optim.zero_grad()
                total += loss.item()
            losses.append(round(total / len(order), 4))
            print(f"fold {k} epoch {epoch} train loss {losses[-1]}", flush=True)
        train_s = time.perf_counter() - t0

        path = adapter_root / f"fold{k}"
        model.save_pretrained(path)
        adapter_bytes = sum(f.stat().st_size for f in path.glob("adapter_model.*"))

        model.eval()
        latencies = []
        for r in held_out:
            enc = tokenizer.apply_chat_template(messages(r), tokenize=True, add_generation_prompt=True,
                                                return_tensors="pt").to(device)
            t1 = time.perf_counter()
            with torch.no_grad():
                out = model.generate(enc, attention_mask=torch.ones_like(enc), max_new_tokens=16,
                                     do_sample=False, pad_token_id=tokenizer.eos_token_id)
            text = tokenizer.decode(out[0, enc.shape[1]:], skip_special_tokens=True).strip()
            latencies.append(time.perf_counter() - t1)
            rel, typ, valid = parse(text)
            rows.append({"item_id": r["id"], "fold": k, "output": text, "valid": valid,
                         "pred_relevant": rel, "pred_event_type": typ,
                         "gold_relevant": r["labels"]["is_relevant"],
                         "gold_event_type": r["labels"]["event_type"]})
        fold_rows = [x for x in rows if x["fold"] == k]
        fold_info.append({"fold": k, "n_train": len(train), "n_held_out": len(held_out),
                          "train_seconds": round(train_s, 1), "train_loss_by_epoch": losses,
                          "adapter_bytes": adapter_bytes,
                          "ms_per_item": round(1000 * sum(latencies) / len(latencies), 1),
                          "metrics": metrics(fold_rows)})
        print(json.dumps(fold_info[-1]), flush=True)

    # Haiku (prompt v2, frozen full prompt) on exactly the same items, from the committed file.
    pred = {x["item_id"]: x for x in haiku["items"]}
    haiku_rows = [{"item_id": x["item_id"], "fold": x["fold"],
                   "pred_relevant": bool(pred[x["item_id"]]["triage"]["is_relevant"]),
                   "pred_event_type": pred[x["item_id"]]["triage"]["event_type"],
                   "gold_relevant": x["gold_relevant"], "gold_event_type": x["gold_event_type"]}
                  for x in rows]
    always_yes = [{**x, "pred_relevant": True, "pred_event_type": "logistics"} for x in rows]
    done = sorted({x["fold"] for x in rows})
    result = {
        "model": MODEL_ID, "revision": MODEL_REVISION, "split": "dev", "label_status": "checked",
        "excluded_few_shot": [r["id"] for r in few_shot], "few_shot_in_every_training_fold": True,
        "config": {"folds": args.folds, "seed": args.seed, "epochs": args.epochs, "lr": args.lr,
                   "lora": {"r": 4, "alpha": 8, "dropout": 0.0, "targets": ["q_proj", "v_proj"]},
                   "batch_size": 1, "device": args.device, "threads": args.threads,
                   "torch": torch.__version__},
        "system_prompt": SYSTEM,
        "trainable_params": sum(p.numel() for p in model.parameters() if p.requires_grad),
        "train_seconds_total": round(sum(f["train_seconds"] for f in fold_info), 1),
        "invalid_outputs": sum(not x["valid"] for x in rows),
        "folds": fold_info,
        "pooled": {"lora": metrics(rows), "haiku_v2": metrics(haiku_rows),
                   "always_yes_logistics": metrics(always_yes)},
        "haiku_by_fold": {k: metrics([x for x in haiku_rows if x["fold"] == k]) for k in done},
        "haiku_ms_per_item": round(haiku["metrics"]["cost"]["latency_ms_per_item"], 1),
        "items": rows,
    }
    args.out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    def f(v):
        return "n/a" if v is None else f"{v:.3f}"

    for name, m in result["pooled"].items():
        print(f"{name:22s} P {f(m['precision'])} R {f(m['recall'])} F1 {f(m['f1'])} "
              f"type acc {f(m['event_type_accuracy'])} (n {m['n']})")
    print(f"train {result['train_seconds_total']} s, invalid outputs {result['invalid_outputs']}, wrote {args.out}")
    tmp.cleanup()


if __name__ == "__main__":
    main()
