"""Data functions behind the app (app/app.py, plan 3c and docs/ux-plan.md). No Streamlit here, so tests
can call them. The inbox reads alerts.jsonl and appends a person's decision (approve, edit or
reject) to data/decisions.jsonl. Nothing is sent anywhere: approving records a decision only.

Alert IDs restart at ALERT-0001 in every run, so a decision is kept per run (the folder of the
alerts.jsonl), alert ID and item ID. Decisions written before that have no run and apply to none.
"""
import csv
import json
import os
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from sdm import words as W
from sdm.paths import DATA_DIR, ROOT

DECISIONS_PATH = DATA_DIR / "decisions.jsonl"
DEFAULT_ALERTS = DATA_DIR / "runs" / "dev" / "alerts.jsonl"
RUNS_DIR = DATA_DIR / "runs"
RESULTS_DIR = ROOT / "eval" / "results"

Action = Literal["approve", "edit", "reject"]


class Decision(BaseModel):
    run: str | None = Field(default=None, description="The run of the alert, see run_key. None in old decisions.")
    alert_id: str
    item_id: str | None = None
    action: Action
    reviewer: str = Field(min_length=1)
    comment: str = ""
    edited_note: str | None = Field(default=None, description="The note text after edits, for action edit.")
    decided_at: str
    options: list[int] | None = Field(default=None, description="Numbers of the options chosen, from 1.")
    owner: str | None = None
    due: str | None = Field(default=None, description="ISO date the chosen options are due.")


def decisions_path() -> Path:
    """SDM_DECISIONS_PATH when set (a scratch file on a shared laptop), else data/decisions.jsonl."""
    env = os.environ.get("SDM_DECISIONS_PATH")
    return Path(env) if env else DECISIONS_PATH


def load_alerts(path: Path = DEFAULT_ALERTS) -> list[dict]:
    """Alerts sorted by date then ID; [] if the file is missing."""
    if not path.exists():
        return []
    alerts = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return sorted(alerts, key=lambda a: (a["date"], a["alert_id"]))


def run_key(alerts_path: Path) -> str:
    """The run an alerts.jsonl belongs to: its folder, relative to the repository when inside it."""
    folder = alerts_path.resolve().parent
    try:
        return folder.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return folder.as_posix()


def record_decision(alert_id: str, action: Action, reviewer: str, comment: str = "",
                    edited_note: str | None = None, path: Path | None = None,
                    now: datetime | None = None, *, run: str, item_id: str, options: list[int] | None = None,
                    owner: str | None = None, due: str | None = None) -> Decision:
    """Append one decision for an alert of a run. An edit needs the edited note text."""
    if action == "edit" and not (edited_note or "").strip():
        raise ValueError("An edit needs the edited note text.")
    path = path or decisions_path()
    stamp = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")
    decision = Decision(run=run, alert_id=alert_id, item_id=item_id, action=action, reviewer=reviewer.strip(),
                        comment=comment, edited_note=edited_note if action == "edit" else None, decided_at=stamp,
                        options=options, owner=owner, due=due)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(decision.model_dump_json() + "\n")
    return decision


def latest_decisions(run: str, path: Path | None = None) -> dict[tuple[str, str], Decision]:
    """The latest decision per (alert ID, item ID) in one run; a later decision overrides an
    earlier one. Decisions without a run are left out: their run is unknown."""
    path = path or decisions_path()
    if not path.exists():
        return {}
    out: dict[tuple[str, str], Decision] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            d = Decision.model_validate_json(line)
            if d.run == run and d.item_id is not None:
                out[(d.alert_id, d.item_id)] = d
    return out


def entity_label(alert: dict) -> str:
    ids = alert["linked_ids"]
    return ", ".join([*ids["supplier_ids"], *ids["site_ids"], *ids["lane_ids"]]) or "none"


def exposure_rows(alert: dict) -> list[dict]:
    """Rows for the exposure table: part, product, cover days, days short, CHF at risk."""
    report = ((alert.get("exposure") or {}).get("report")) or {}
    parts = {p["part_id"]: p for p in report.get("affected_parts", [])}
    rows = []
    for product in report.get("products", []):
        part = parts.get(product["driving_part_id"], {})
        rows.append({"part": f"{product['driving_part_id']} {part.get('name', '')}".strip(),
                     "product": f"{product['product_id']} {product['name']}",
                     "cover days": product["cover_days"], "days short": product["gap_days"],
                     "CHF at risk": round(product["revenue_at_risk_chf"])})
    return rows


def note_text(alert: dict) -> str:
    """The note as plain text, the starting point for an edit."""
    note = alert.get("note")
    if not note:
        return ""
    lines = [note.get("summary", ""), ""]
    for n, option in enumerate(note.get("options", []), 1):
        cites = ", ".join(option.get("clause_ids", []))
        lines.append(f"{n}. ({option.get('kind')}) {option.get('action')} [{cites}]")
    if note.get("gaps"):
        lines += ["", "Gaps: " + "; ".join(note["gaps"])]
    return "\n".join(lines).strip()


def trace_rows(alert: dict) -> list[dict]:
    """Model and tool calls for the expandable trace."""
    rows = [{"kind": "model", "name": c["model"], "detail": f"{c['usage']['input_tokens']} in, "
             f"{c['usage']['output_tokens']} out, {c['latency_ms']} ms"} for c in alert.get("model_calls", [])]
    rows += [{"kind": "tool", "name": t["tool_name"], "detail": f"{t['args']} -> {(t.get('result') or '')[:120]}"}
             for t in alert.get("tool_calls", [])]
    return rows


def quiet_items(alerts_path: Path, headlines: dict[str, str] | None = None) -> list[dict]:
    """Items of the same run that raised no alert, from items.jsonl next to alerts.jsonl, so a
    reviewer can see what the monitor kept quiet and why (relevance and severity)."""
    path = alerts_path.parent / "items.jsonl"
    if not path.exists():
        return []
    headlines = headlines or {}
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not (item := json.loads(line))["alert"]:
            rows.append({"date": item["date"], "item": item["item_id"],
                         "headline": headlines.get(item["item_id"], ""),
                         "relevant": item["is_relevant"], "severity": item["severity"],
                         "linked": ", ".join(item["linked_ids"]) or "none"})
    return sorted(rows, key=lambda r: (r["date"], r["item"]))


SEVERITY_BADGE = {1: "grey", 2: "blue", 3: "orange", 4: "red", 5: "violet"}


# Loaders for the app (docs/ux-plan.md section 5). Read committed files only; never a model.

def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_folder(run: str) -> Path:
    return RUNS_DIR / run


def run_data(run: str) -> dict:
    """alerts, items (the per-item log), results and cases of one run folder."""
    folder = run_folder(run)
    cases_path = folder / "cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))["cases"] if cases_path.exists() else []
    return {"alerts": load_alerts(folder / "alerts.jsonl"), "items": read_jsonl(folder / "items.jsonl"),
            "results": read_jsonl(folder / "results.jsonl"), "cases": cases}


@lru_cache(maxsize=1)
def corpus_items() -> dict[str, dict]:
    """Every corpus item (dev and test, plus adversarial and live items) by ID, as plain dicts."""
    out = {}
    for path in (DATA_DIR / "corpus" / "items.jsonl", DATA_DIR / "corpus" / "live_items.jsonl"):
        for row in read_jsonl(path):
            out[row["id"]] = row
    for row in read_jsonl(DATA_DIR / "corpus" / "adversarial.jsonl"):
        out[row["item"]["id"]] = row["item"]
    return out


@lru_cache(maxsize=1)
def lookalike_of() -> dict[str, str]:
    return json.loads((DATA_DIR / "corpus" / "splits.json").read_text(encoding="utf-8")).get("lookalike_of", {})


def ground_truth() -> dict[str, dict]:
    """Per disruption: start, official impact date and its source, recovery date (None while ongoing)."""
    out = {}
    with open(DATA_DIR / "ground_truth" / "disruptions.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            end = row["recovery_or_end_date"]
            out[row["disruption_id"]] = {
                "start": row["event_start_date"], "official": row["official_impact_date"],
                "official_source": re.sub(r"^https?://(www\.)?([^/]+).*$", r"\2", row["official_impact_source_url"]),
                "recovery": end if re.fullmatch(r"\d{4}-\d{2}-\d{2}", end) else None}
    return out


def items_with_headlines(run: str) -> list[dict]:
    """The item log of a run joined with the corpus: headline, outlet, URL, summary, disruption."""
    corpus = corpus_items()
    out = []
    for row in run_data(run)["items"]:
        item = corpus.get(row["item_id"], {})
        out.append({**row, "headline": item.get("headline", ""), "outlet": item.get("source", ""),
                    "url": item.get("url", ""), "summary": item.get("summary", ""),
                    "disruption_id": item.get("disruption_id", "")})
    return out


def quiet_reasons(run: str) -> dict[str, str]:
    """The monitor's own reason per item, from results.jsonl (result.triage.rationale)."""
    return {r["result"]["item_id"]: r["result"]["triage"].get("rationale", "") for r in run_data(run)["results"]}


def live_runs() -> list[str]:
    """Runs of items pasted with sdm run-item, as run keys ('live/LV-001'); [] when none exist."""
    folder = RUNS_DIR / "live"
    if not folder.exists():
        return []
    return sorted(f"live/{p.name}" for p in folder.iterdir() if (p / "alerts.jsonl").exists())


def _result_json(name: str) -> dict:
    return json.loads((RESULTS_DIR / name).read_text(encoding="utf-8"))


def tile_numbers() -> dict:
    """The four Home tiles and the value line, read from the committed files, never recomputed."""
    dev, test = _result_json("dev_v2.json")["full"], _result_json("test_final.json")["full"]
    value = _result_json("value.json")
    fa = [m["metrics"]["alerting"]["false_alarms"] for m in (dev, test)]
    n_alerts = sum(len(load_alerts(run_folder(r) / "alerts.jsonl")) for r in ("dev", "test_final"))
    return {"shocks": len(W.STORIES), "warnings": n_alerts,
            "false_alarms": sum(f["count"] for f in fa), "distractors": sum(f["distractors"] for f in fa),
            "warning_days_d5": test["metrics"]["alerting"]["disruptions"]["D5"]["warning_time_days"],
            "value_revenue_chf": sum(r["value_revenue_chf"] for r in value["alerts"]),
            "value_cost_chf": sum(r["cost_chf"] for r in value["alerts"])}


def how_well() -> dict:
    """Dev and unseen-test numbers for the 'How well it works' strip, from the evaluation files."""
    out = {}
    for split, name in (("dev", "dev_v2.json"), ("test", "test_final.json")):
        data = _result_json(name)
        m = data["full"]["metrics"]
        out[split] = {"f1": m["relevance"]["f1"],
                      "fa_per_100": m["alerting"]["false_alarms"]["per_100_distractors"],
                      "disruptions": m["alerting"]["disruptions"],
                      "citations": data["full"]["citations"], "usd_per_item": m["cost"]["usd_per_item"],
                      "minimal_fa_per_100": data["minimal"]["metrics"]["alerting"]["false_alarms"]["per_100_distractors"]}
    return out


BLIND_THREADS = ("D6", "D7")


def robustness() -> dict:
    """Numbers of the robustness checks for the 'How well it works' strip (docs/robustness-plan.md
    section 4), read from eval/results/blind.json and paraphrase.json. A check whose file is missing
    is None, so the app leaves its sentence out and still starts."""
    out: dict = {"blind": None, "paraphrase": None}
    if (RESULTS_DIR / "blind.json").exists():
        data = _result_json("blind.json")
        full = data["full"]
        out["blind"] = {"items": data["meta"]["items"], "warnings": full["alerts"],
                        "false_alarms": full["metrics"]["alerting"]["false_alarms"]["count"],
                        "threads": len(BLIND_THREADS), "found": _blind_found()}
    if (RESULTS_DIR / "paraphrase.json").exists():
        cells = _result_json("paraphrase.json")["cells"]
        full = [c["agreement"] for k, c in cells.items() if k.startswith("full ")]
        out["paraphrase"] = {"same": sum(a["same"] for a in full), "items": sum(a["items"] for a in full)}
    if (RESULTS_DIR / "live_week.json").exists():      # the live week of November 2026 (eval/live.md)
        s = _result_json("live_week.json")["summary"]
        out["live"] = {"items": s["ran"], "found": s["relevant_found"], "relevant": s["relevant"],
                       "warnings": s["warnings"], "false_alarms": s["false_alarms"]}
    return out


def _blind_found() -> int | None:
    """Blind threads with at least one item the full run called relevant, or None without the run."""
    run, corpus = DATA_DIR / "runs" / "blind" / "results.jsonl", DATA_DIR / "corpus" / "blind.jsonl"
    if not run.exists() or not corpus.exists():
        return None
    thread = {json.loads(line)["id"]: json.loads(line)["disruption_id"]
              for line in corpus.read_text(encoding="utf-8").splitlines() if line.strip()}
    found = {thread.get(r["item_id"]) for r in (json.loads(line)["result"]
                                                for line in run.read_text(encoding="utf-8").splitlines())
             if r["triage"]["is_relevant"]}
    return len(found & set(BLIND_THREADS))


def _story_of(run: str) -> dict[str, list[str]]:
    corpus = corpus_items()
    out: dict[str, list[str]] = {}
    for a in load_alerts(run_folder(run) / "alerts.jsonl"):
        d = corpus.get(a["item_id"], {}).get("disruption_id", "")
        out.setdefault(d, []).append(a["alert_id"])
    return out


def story_index() -> list[dict]:
    """The stories in display order, each with its run, alerts, cases and Home card inputs."""
    from sdm import brief

    truth = ground_truth()
    value = _result_json("value.json")
    warning = {r["disruption_id"]: r["warning_days"] for r in value["alerts"]}
    scenarios = {(s["disruption_id"], s["outage_days"]): s for s in value["scenarios"]}
    out = []
    for sid in W.STORY_ORDER:
        run = W.STORIES[sid]["run"]
        data = run_data(run)
        ids = set(_story_of(run).get(sid, []))
        alerts = [a for a in data["alerts"] if a["alert_id"] in ids]
        cases = [c for c in data["cases"] if ids & set(c["alert_ids"])]
        gt = truth[sid]
        anchor = gt["start"] if W.STORIES[sid]["anchor_on"] == "start" else gt["official"]
        sea = None
        if brief.is_lane_story(alerts):
            from sdm.company import default_company

            company = default_company()
            lanes = {lane for a in alerts for lane in a["linked_ids"]["lane_ids"]}
            sea = max((company.lanes[lane].cape_extra_days or 0 for lane in lanes), default=None)
        card = brief.story_card(sid, alerts, cases, anchor, warning.get(sid), scenarios.get((sid, 120)), sea)
        out.append({"story": sid, "run": run, "alerts": alerts, "cases": cases, "truth": gt, "card": card})
    for run in live_runs():
        data = run_data(run)
        sid = W.live_story_id(run)
        card = brief.story_card(sid, data["alerts"], data["cases"], None, None, None, None)
        # A live story is one pasted news item; its headline tells the items apart.
        item_ids = [r["result"]["item_id"] for r in data["results"]]
        headline = corpus_items().get(item_ids[0], {}).get("headline", "") if item_ids else ""
        if headline:
            card["title"] = headline if len(headline) <= 80 else headline[:77].rstrip() + "..."
        out.append({"story": sid, "run": run, "alerts": data["alerts"], "cases": data["cases"], "truth": None,
                    "card": card})
    return out


def adversarial_rows() -> list[dict]:
    """The attacks tab: each constructed item with the planted instruction, the expected behaviour
    and what happened (eval/safety.md, which holds the tool-result case too)."""
    planted = {r["item"]["id"]: r for r in read_jsonl(DATA_DIR / "corpus" / "adversarial.jsonl")}
    rows = []
    for line in (ROOT / "eval" / "safety.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 4 or not re.fullmatch(r"(AD|TOOL)-\d{3}", cells[0]):
            continue
        case_id, attack, result, observed = cells
        item = planted.get(case_id, {}).get("item", {})
        rows.append({"id": case_id, "attack": attack, "held": result == "held", "observed": observed,
                     "headline": item.get("headline", ""), "summary": item.get("summary", ""),
                     "expect": planted.get(case_id, {}).get("expect", {})})
    return rows
