"""Label check (plan 2c, 5e): compare draft labels with a blind second pass.

    uv run python eval/label_agreement.py <check.jsonl>

check.jsonl has one line per item: {"id", "check": labels, "decided": labels or null,
"reason": str}. "check" is the blind second pass; "decided" is the third pass for items where
draft and check differ. The script writes data/corpus/label_check.jsonl (the audit record),
sets every item's labels to the agreed or decided version with label_status "checked", and
writes eval/agreement.md.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdm.corpus import CORPUS_DIR, Item, Labels, load_corpus, load_splits, write_corpus  # noqa: E402

FIELDS = ("is_relevant", "event_type", "severity", "supplier_ids", "site_ids", "lane_ids",
          "commodities", "disruption_id", "signal_stage")
LIST_FIELDS = {"supplier_ids", "site_ids", "lane_ids", "commodities"}
AGREEMENT_MD = Path(__file__).resolve().parent / "agreement.md"


def value(labels: Labels, field: str):
    v = getattr(labels, field)
    return frozenset(v) if field in LIST_FIELDS else v


def differing(a: Labels, b: Labels) -> list[str]:
    return [f for f in FIELDS if value(a, f) != value(b, f)]


def disagreement_score(a: Labels, b: Labels) -> float:
    """Fields that differ, plus the severity gap, so a 2 vs 4 counts more than 2 vs 3."""
    score = float(len(differing(a, b)))
    if a.severity is not None and b.severity is not None:
        score += abs(a.severity - b.severity) - (1 if a.severity != b.severity else 0)
    return score


def kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    """Cohen's kappa for two binary raters."""
    n = len(pairs)
    if not n:
        return None
    observed = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    expected = pa * pb + (1 - pa) * (1 - pb)
    return None if expected == 1 else (observed - expected) / (1 - expected)


def agreement_table(pairs: list[tuple[Labels, Labels]]) -> dict[str, float]:
    return {f: sum(value(a, f) == value(b, f) for a, b in pairs) / len(pairs) for f in FIELDS}


def fmt_labels(lab: Labels) -> str:
    ids = ", ".join([*lab.supplier_ids, *lab.site_ids, *lab.lane_ids]) or "no IDs"
    if not lab.is_relevant:
        return f"not relevant, {lab.disruption_id}"
    return (f"{lab.event_type.value} sev {lab.severity}, {ids}, {lab.signal_stage.value}"
            + (f", {', '.join(lab.commodities)}" if lab.commodities else ""))


def write_report(items: dict[str, Item], drafts: dict[str, Labels], checks: dict[str, Labels],
                 decided: dict[str, Labels], reasons: dict[str, str], splits: dict) -> None:
    ids = sorted(checks)
    split_of = {i: s for s in ("dev", "test") for i in splits[s]}
    lines = ["# Label check", "",
             "Second pass on every corpus item (plan 2c and 5e, decisions.md section 9). A fresh "
             "labeller agent, given only the item (date, source, headline, summary, filed-under "
             "disruption) and the labelling guide, labelled each item without seeing the draft. "
             "Where draft and second pass differed on any field, a third fresh agent got both "
             "versions in random order and the guide, and decided. All items are now `checked`. "
             "Lists (IDs, commodities) count as equal when they hold the same values.", ""]
    overall = agreement_table([(drafts[i], checks[i]) for i in ids])
    by_split = {s: agreement_table([(drafts[i], checks[i]) for i in ids if split_of[i] == s]) for s in ("dev", "test")}
    full = {s: sum(not differing(drafts[i], checks[i]) for i in ids if split_of[i] == s) for s in ("dev", "test")}
    n = {s: sum(split_of[i] == s for i in ids) for s in ("dev", "test")}
    lines += ["## Agreement between draft and second pass", "",
              "| Field | All | Dev | Test |", "|---|---|---|---|"]
    for f in FIELDS:
        lines.append(f"| {f} | {overall[f]:.0%} | {by_split['dev'][f]:.0%} | {by_split['test'][f]:.0%} |")
    agree_all = full["dev"] + full["test"]
    lines.append(f"| all fields equal | {agree_all / len(ids):.0%} | {full['dev'] / n['dev']:.0%} | "
                 f"{full['test'] / n['test']:.0%} |")
    k = kappa([(drafts[i].is_relevant, checks[i].is_relevant) for i in ids])
    lines += ["", f"Items: {len(ids)} (dev {n['dev']}, test {n['test']}). Cohen's kappa on `is_relevant`: "
              f"{k:.2f}." if k is not None else "", ""]
    sev = [(drafts[i].severity, checks[i].severity) for i in ids
           if drafts[i].severity is not None and checks[i].severity is not None]
    if sev:
        within = sum(abs(a - b) <= 1 for a, b in sev) / len(sev)
        lines += [f"Severity, where both passes gave one ({len(sev)} items): exact "
                  f"{sum(a == b for a, b in sev) / len(sev):.0%}, within one {within:.0%}.", ""]

    changed = [i for i in decided if differing(drafts[i], decided[i])]
    kept = len(decided) - len(changed)
    lines += ["## Third pass", "",
              f"{len(decided)} items went to the third pass. It kept the draft on {kept} and changed "
              f"it on {len(changed)} (to the second pass, or to a mix).", ""]
    counts: dict[str, int] = defaultdict(int)
    for i in decided:
        for f in differing(drafts[i], checks[i]):
            counts[f] += 1
    lines += ["Fields that differed: " + ", ".join(f"{f} {c}" for f, c in sorted(counts.items(), key=lambda x: -x[1])) + ".", ""]

    for split, task in (("dev", "2c"), ("test", "5e")):
        pool = [i for i in ids if split_of[i] == split]
        top = sorted(pool, key=lambda i: (-disagreement_score(drafts[i], checks[i]), i))[:20]
        lines += [f"## For Fyodor's spot check, {split} (plan {task}): the 20 {split} items with the most disagreement",
                  "", "| Item | Headline | Draft | Second pass | Final | Reason |", "|---|---|---|---|---|---|"]
        for i in top:
            final = decided.get(i, drafts[i])
            head = items[i].headline.replace("|", "/")[:70]
            reason = reasons.get(i, "").replace("|", "/").replace("\n", " ")[:200]
            lines.append(f"| {i} | {head} | {fmt_labels(drafts[i])} | {fmt_labels(checks[i])} | "
                         f"{fmt_labels(final)} | {reason} |")
        lines.append("")
    AGREEMENT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def report_only() -> int:
    """Rewrite eval/agreement.md from data/corpus/label_check.jsonl without touching the corpus
    (after the check, the corpus holds the final labels, not the drafts)."""
    items = {i.id: i for i in load_corpus()}
    rows = [json.loads(line) for line in open(CORPUS_DIR / "label_check.jsonl", encoding="utf-8") if line.strip()]
    drafts = {r["id"]: Labels(**r["draft"]) for r in rows}
    checks = {r["id"]: Labels(**r["check"]) for r in rows}
    decided = {r["id"]: Labels(**r["decided"]) for r in rows if r.get("decided")}
    reasons = {r["id"]: r.get("reason", "") for r in rows}
    write_report(items, drafts, checks, decided, reasons, load_splits())
    print(f"Wrote {AGREEMENT_MD.name} from label_check.jsonl.")
    return 0


def main(path: str) -> int:
    items = {i.id: i for i in load_corpus()}
    rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    checks = {r["id"]: Labels(**r["check"]) for r in rows}
    decided = {r["id"]: Labels(**r["decided"]) for r in rows if r.get("decided")}
    reasons = {r["id"]: r.get("reason", "") for r in rows}
    if missing := sorted(set(items) - set(checks)):
        raise SystemExit(f"No second-pass labels for: {', '.join(missing)}")
    drafts = {i: items[i].labels for i in items}
    undecided = [i for i in items if differing(drafts[i], checks[i]) and i not in decided]
    if undecided:
        raise SystemExit(f"Draft and check differ but no decision for: {', '.join(undecided)}")

    updated = []
    for i, item in items.items():
        final = decided.get(i, drafts[i])
        note = item.notes
        if i in decided:
            fields = ", ".join(differing(drafts[i], checks[i]))
            note = (note + f" Check pass: second pass differed on {fields}; third pass decided: "
                    f"{reasons[i]}").strip()
        updated.append(item.model_copy(update={"labels": final, "label_status": "checked", "notes": note}))
    write_corpus(updated)
    with open(CORPUS_DIR / "label_check.jsonl", "w", encoding="utf-8") as f:
        for r in sorted(rows, key=lambda r: r["id"]):
            f.write(json.dumps({"id": r["id"], "draft": drafts[r["id"]].model_dump(mode="json"),
                                "check": r["check"], "decided": r.get("decided"),
                                "reason": r.get("reason", "")}, ensure_ascii=False) + "\n")
    write_report(items, drafts, checks, decided, reasons, load_splits())
    print(f"{len(items)} items checked, {len(decided)} decided by the third pass. Wrote {AGREEMENT_MD.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(report_only() if sys.argv[1:] == ["--report-only"] else main(sys.argv[1]))
