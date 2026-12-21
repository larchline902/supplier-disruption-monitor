"""Label check of the blind window (docs/robustness-plan.md section 1, method of eval/agreement.md).

    uv run python eval/blind_labels.py <passes.jsonl>

passes.jsonl has one line per blind item: {"id", "draft": labels, "check": labels, "decided": labels
or null, "reason": str}. "draft" is the first labeller's, "check" the blind second pass, "decided"
the third pass on items where the two differ. The script sets every blind item's labels to the
agreed or decided version with label_status "checked", writes data/corpus/blind_label_check.jsonl
(the audit record) and appends or replaces the "Blind window" section of eval/agreement.md.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.label_agreement import FIELDS, AGREEMENT_MD, agreement_table, differing, fmt_labels, kappa  # noqa: E402
from sdm.corpus import BLIND_PATH, CORPUS_DIR, Item, Labels, load_corpus, write_corpus  # noqa: E402

AUDIT_PATH = CORPUS_DIR / "blind_label_check.jsonl"
SECTION = "## Blind window"
GROUPS = {"D6": "D6", "D7": "D7", "distractor": "BX"}


def merge(items: list[Item], rows: list[dict]) -> tuple[list[Item], dict, dict, dict, dict]:
    """The items with their checked labels, and the drafts, checks, decisions and reasons."""
    drafts = {r["id"]: Labels(**r["draft"]) for r in rows}
    checks = {r["id"]: Labels(**r["check"]) for r in rows}
    decided = {r["id"]: Labels(**r["decided"]) for r in rows if r.get("decided")}
    reasons = {r["id"]: r.get("reason", "") for r in rows}
    ids = {i.id for i in items}
    if missing := sorted(ids - set(checks)):
        raise ValueError(f"No second-pass labels for: {', '.join(missing)}")
    if extra := sorted(set(checks) - ids):
        raise ValueError(f"Labels for items not in the blind file: {', '.join(extra)}")
    if undecided := sorted(i for i in ids if differing(drafts[i], checks[i]) and i not in decided):
        raise ValueError(f"Draft and check differ but no third pass for: {', '.join(undecided)}")
    out = []
    for item in items:
        final = decided.get(item.id, drafts[item.id])
        note = item.notes.split(" Check pass:")[0].removeprefix("Check pass:").strip() if "Check pass:" in item.notes \
            else item.notes  # a rerun replaces the note instead of adding a second one
        if item.id in decided:
            fields = ", ".join(differing(drafts[item.id], checks[item.id]))
            note = (note + f" Check pass: second pass differed on {fields}; third pass decided: "
                    f"{reasons[item.id]}").strip()
        out.append(item.model_copy(update={"labels": final, "label_status": "checked", "notes": note}))
    return out, drafts, checks, decided, reasons


def section(items: list[Item], drafts: dict, checks: dict, decided: dict, reasons: dict) -> list[str]:
    ids = sorted(checks)
    group = {i.id: GROUPS[i.disruption_id] for i in items}
    heads = {i.id: i.headline for i in items}
    cols = ("D6", "D7", "BX")
    overall = agreement_table([(drafts[i], checks[i]) for i in ids])
    by = {g: agreement_table([(drafts[i], checks[i]) for i in ids if group[i] == g]) for g in cols
          if any(group[i] == g for i in ids)}
    lines = [SECTION, "",
             "The 2025 blind window (`data/corpus/blind.jsonl`, docs/robustness-plan.md section 1), labelled before "
             "any model saw it, with the same method: a draft by a labeller agent that saw only the item and the "
             "guide, a blind second pass by a fresh agent, and a third fresh agent on every disagreement with both "
             "versions in random order. All items are `checked`. Audit record: `data/corpus/blind_label_check.jsonl`.",
             "", "| Field | All | " + " | ".join(by) + " |", "|---|---|" + "---|" * len(by)]
    for f in FIELDS:
        lines.append(f"| {f} | {overall[f]:.0%} | " + " | ".join(f"{by[g][f]:.0%}" for g in by) + " |")
    full = {g: [i for i in ids if group[i] == g] for g in by}
    same = {g: sum(not differing(drafts[i], checks[i]) for i in full[g]) for g in by}
    lines.append(f"| all fields equal | {sum(same.values()) / len(ids):.0%} | "
                 + " | ".join(f"{same[g] / len(full[g]):.0%}" for g in by) + " |")
    k = kappa([(drafts[i].is_relevant, checks[i].is_relevant) for i in ids])
    lines += ["", f"Items: {len(ids)} ({', '.join(f'{g} {len(full[g])}' for g in by)}). Cohen's kappa on "
              f"`is_relevant`: {'n/a, one class only' if k is None else f'{k:.2f}'}.", ""]
    sev = [(drafts[i].severity, checks[i].severity) for i in ids
           if drafts[i].severity is not None and checks[i].severity is not None]
    if sev:
        lines += [f"Severity, where both passes gave one ({len(sev)} items): exact "
                  f"{sum(a == b for a, b in sev) / len(sev):.0%}, within one "
                  f"{sum(abs(a - b) <= 1 for a, b in sev) / len(sev):.0%}.", ""]
    changed = [i for i in decided if differing(drafts[i], decided[i])]
    counts: dict[str, int] = defaultdict(int)
    for i in decided:
        for f in differing(drafts[i], checks[i]):
            counts[f] += 1
    lines += [f"Third pass: {len(decided)} items; it kept the draft on {len(decided) - len(changed)} and changed it "
              f"on {len(changed)}." + (" Fields that differed: " + ", ".join(
                  f"{f} {c}" for f, c in sorted(counts.items(), key=lambda x: (-x[1], x[0]))) + "." if counts else ""),
              ""]
    if decided:
        lines += ["| Item | Headline | Draft | Second pass | Final | Reason |", "|---|---|---|---|---|---|"]
        for i in sorted(decided):
            reason = reasons.get(i, "").replace("|", "/").replace("\n", " ")[:200]
            lines.append(f"| {i} | {heads[i].replace('|', '/')[:70]} | {fmt_labels(drafts[i])} | "
                         f"{fmt_labels(checks[i])} | {fmt_labels(decided[i])} | {reason} |")
        lines.append("")
    return lines


def write_section(lines: list[str], path: Path = AGREEMENT_MD) -> None:
    """Append the section, or replace it if it is there (a rerun gives the same file)."""
    text = path.read_text(encoding="utf-8")
    if SECTION in text:
        text = text[:text.index(SECTION)].rstrip("\n") + "\n"
    path.write_text(text.rstrip("\n") + "\n\n" + "\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")


def main(path: str) -> int:
    items = load_corpus(BLIND_PATH)
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    merged, drafts, checks, decided, reasons = merge(items, rows)
    write_corpus(merged, BLIND_PATH)
    with open(AUDIT_PATH, "w", encoding="utf-8") as f:
        f.writelines(json.dumps({k: r.get(k) for k in ("id", "draft", "check", "decided", "reason")},
                                ensure_ascii=False) + "\n" for r in sorted(rows, key=lambda r: r["id"]))
    write_section(section(merged, drafts, checks, decided, reasons))
    print(f"{len(merged)} blind items checked, {len(decided)} decided by a third pass. Wrote {AGREEMENT_MD.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
