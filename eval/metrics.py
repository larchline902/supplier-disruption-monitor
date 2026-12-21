"""Evaluation metrics. Definitions: eval/README.md. Plain functions on plain inputs."""
import csv
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from sdm.cache import Usage
from sdm.costs import PRICES_USD_PER_MTOK
from sdm.corpus import AS_OF, Labels
from sdm.paths import DATA_DIR
from sdm.triage import Triage, TriageLinks, is_alert

DISRUPTIONS_CSV = DATA_DIR / "ground_truth" / "disruptions.csv"
SUDDEN = ("D1", "D2", "D3", "D6", "D7")  # D6, D7: the blind window (docs/robustness-plan.md)
SLOW = ("D4", "D5")



@dataclass
class Row:
    """One scored item: gold labels and the system's prediction."""

    item_id: str
    date: date
    gold: Labels
    triage: Triage
    links: TriageLinks
    usage_by_model: dict[str, Usage] = field(default_factory=dict)
    latency_ms: int = 0

    @property
    def pred_relevant(self) -> bool:
        return self.triage.is_relevant

    @property
    def alert(self) -> bool:
        return is_alert(self.triage, self.links)

    def pred_ids(self, kind: str) -> set[str]:
        if not self.pred_relevant:
            return set()
        return set(_ids(self.links, kind))

    def gold_ids(self, kind: str) -> set[str]:
        return set(_ids(self.gold, kind))


@dataclass
class Window:
    disruption_id: str
    event_start: date
    official_impact: date
    end: date


def _ids(obj: Labels | TriageLinks, kind: str) -> list[str]:
    if kind == "all":
        return [*obj.supplier_ids, *obj.site_ids, *obj.lane_ids]
    return getattr(obj, f"{kind}_ids")


def _ratio(a: float, b: float) -> float | None:
    return a / b if b else None


def prf(tp: int, fp: int, fn: int) -> dict:
    p, r = _ratio(tp, tp + fp), _ratio(tp, tp + fn)
    f1 = 2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None else None)
    return {"precision": p, "recall": r, "f1": f1, "tp": tp, "fp": fp, "fn": fn}


def relevance(rows: list[Row]) -> dict:
    tp = sum(r.pred_relevant and r.gold.is_relevant for r in rows)
    fp = sum(r.pred_relevant and not r.gold.is_relevant for r in rows)
    fn = sum(not r.pred_relevant and r.gold.is_relevant for r in rows)
    return prf(tp, fp, fn)


def event_type_accuracy(rows: list[Row]) -> dict:
    gold = [r for r in rows if r.gold.is_relevant]
    correct = sum(r.pred_relevant and r.triage.event_type == r.gold.event_type for r in gold)
    return {"accuracy": _ratio(correct, len(gold)), "n": len(gold)}


def severity_scores(rows: list[Row]) -> dict:
    gold = [r for r in rows if r.gold.is_relevant]
    pred = [(r.triage.severity if r.pred_relevant else None, r.gold.severity) for r in gold]
    exact = sum(p is not None and p == g for p, g in pred)
    within = sum(p is not None and abs(p - g) <= 1 for p, g in pred)
    return {"exact": _ratio(exact, len(gold)), "within_one": _ratio(within, len(gold)), "n": len(gold)}


def linking(rows: list[Row]) -> dict:
    out = {}
    for kind in ("supplier", "site", "lane", "all"):
        tp = fp = fn = 0
        for r in rows:
            pred, gold = r.pred_ids(kind), r.gold_ids(kind)
            tp += len(pred & gold)
            fp += len(pred - gold)
            fn += len(gold - pred)
        out[kind] = prf(tp, fp, fn)
    return out


def load_windows(path: Path = DISRUPTIONS_CSV) -> dict[str, Window]:
    windows = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            end = row["recovery_or_end_date"]
            windows[row["disruption_id"]] = Window(
                disruption_id=row["disruption_id"],
                event_start=date.fromisoformat(row["event_start_date"]),
                official_impact=date.fromisoformat(row["official_impact_date"]),
                end=date.fromisoformat(end) if end[:4].isdigit() else AS_OF)
    return windows


def right_entities(rows: list[Row], disruption_id: str) -> set[str]:
    return set().union(*(r.gold_ids("all") for r in rows if r.gold.disruption_id == disruption_id))


def first_alert(rows: list[Row], disruption_id: str) -> Row | None:
    target = right_entities(rows, disruption_id)
    hits = [r for r in rows if r.gold.disruption_id == disruption_id and r.alert
            and r.links.entity_ids & target]
    return min(hits, key=lambda r: (r.date, r.item_id), default=None)


def alerting(rows: list[Row], windows: dict[str, Window]) -> dict:
    present = sorted({r.gold.disruption_id for r in rows} - {"distractor"})
    per = {}
    for d in present:
        w = windows[d]
        first = first_alert(rows, d)
        items = sorted((r for r in rows if r.gold.disruption_id == d), key=lambda r: (r.date, r.item_id))
        entry = {"alerts": sum(r.alert for r in items), "items": len(items),
                 "first_alert": first.item_id if first else None,
                 "first_alert_date": first.date.isoformat() if first else None}
        if d in SUDDEN:
            entry["time_to_alert_days"] = (first.date - w.event_start).days if first else None
            head = items[0]
            entry["first_signal_ok"] = bool(
                head.alert and head.links.entity_ids & right_entities(rows, d)
                and head.triage.severity is not None and head.gold.severity is not None
                and abs(head.triage.severity - head.gold.severity) <= 1)
        else:
            entry["warning_time_days"] = (w.official_impact - first.date).days if first else None
        per[d] = entry

    distractors = [r for r in rows if r.gold.disruption_id == "distractor"]
    false_alarms = [r for r in distractors if r.alert]
    by_window = {d: sum(windows[d].event_start <= r.date <= windows[d].end for r in false_alarms)
                 for d in windows}
    return {
        "disruptions": per,
        "false_alarms": {
            "count": len(false_alarms), "distractors": len(distractors),
            "per_100_distractors": _ratio(100 * len(false_alarms), len(distractors)),
            "per_window": by_window,
            "items": [r.item_id for r in false_alarms],
        },
        "alerts_total": sum(r.alert for r in rows),
    }


def cost(rows: list[Row]) -> dict:
    by_model: dict[str, Usage] = {}
    for r in rows:
        for model, u in r.usage_by_model.items():
            by_model[model] = by_model.get(model, Usage()) + u
    n = len(rows)
    out = {"items": n, "by_model": {}}
    total_usd = 0.0
    for model, u in sorted(by_model.items()):
        price_in, price_out = PRICES_USD_PER_MTOK.get(model, (float("nan"), float("nan")))
        usd = (u.input_tokens * price_in + u.output_tokens * price_out) / 1e6
        total_usd += usd
        out["by_model"][model] = {
            "input_tokens": u.input_tokens, "output_tokens": u.output_tokens, "requests": u.requests,
            "usd": usd, "usd_per_item": _ratio(usd, n),
            "input_tokens_per_item": _ratio(u.input_tokens, n),
            "output_tokens_per_item": _ratio(u.output_tokens, n)}
    tokens = sum(u.input_tokens + u.output_tokens for u in by_model.values())
    out["usd_total"] = total_usd
    out["usd_per_item"] = _ratio(total_usd, n)
    out["tokens_per_item"] = _ratio(tokens, n)
    out["latency_ms_per_item"] = _ratio(sum(r.latency_ms for r in rows), n)
    return out


def evaluate(rows: list[Row], windows: dict[str, Window] | None = None) -> dict:
    windows = windows if windows is not None else load_windows()
    return {
        "relevance": relevance(rows),
        "event_type": event_type_accuracy(rows),
        "severity": severity_scores(rows),
        "linking": linking(rows),
        "alerting": alerting(rows, windows),
        "cost": cost(rows),
        "flagged": [r.item_id for r in rows if r.triage.error],
    }
