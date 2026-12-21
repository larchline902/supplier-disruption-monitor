"""Evaluation on dev (plan 3d, rerun after the prompt tuning of 4e): the whole pipeline for
both triage prompts, scored on every metric in docs/decisions.md section 8, plus cases per
disruption, budget trips, cost per item by model and the citation validity of the notes.

    uv run python eval/run_dev.py --cache replay               # v2, zero API calls
    uv run python eval/run_dev.py --version v1 --cache replay  # v1, before the tuning

v1: the one-line prompt and full prompt v1, retrieval without a threshold; writes
data/runs/dev_v1/<prompt>/ and eval/results/dev_v1.md.
v2: the one-line prompt and full prompt v2 (docs/prompt-changelog.md), retrieval with the
threshold of eval/retrieval.md; writes data/runs/dev/ (full), data/runs/dev_minimal/ and
eval/results/dev_v2.md. The inbox and the demo read data/runs/dev.

    uv run python eval/run_dev.py --embedder fastembed --cache record   # MiniLM, on a laptop

--embedder fastembed (docs/robustness-plan.md section 3): the full prompt v2.1 again, with retrieval
on the MiniLM index (scripts/build_index.py) and note calls keyed under the cache variant "minilm";
writes data/runs/dev_minilm/ and eval/results/dev_v2_minilm.md and .json, side by side with the
recorded hash run (data/runs/dev): the dev_v2 metrics, the citation check, the judges' scores
(eval/judge.py) and the share of notes that cite the same clause set. Alerts must be identical,
since retrieval touches only the notes; a difference stops the run as a bug. The test split stays
closed: there is no MiniLM run on test.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.check_citations import check_alerts, clause_texts  # noqa: E402
from eval.judge import CRITERIA, JUDGE_MODELS, judge  # noqa: E402
from eval.metrics import Row, evaluate, load_windows  # noqa: E402
from sdm.agent import Assessment  # noqa: E402
from sdm.cache import CacheMode, ModelCache, Usage, use_cache  # noqa: E402
from sdm.corpus import load_corpus, split_items  # noqa: E402
from sdm.mitigation import NoteMaker, _exposure_text  # noqa: E402
from sdm.pipeline import RUNS_DIR, ItemResult, PipelineConfig, run_pipeline  # noqa: E402
from sdm.triage import FEW_SHOT_URLS  # noqa: E402

HERE = Path(__file__).resolve().parent
PROMPTS = ("minimal", "full")
# Per version: the triage prompt behind each column, the run folders and whether retrieval
# uses the chosen threshold.
VERSIONS = {
    "v1": {"prompts": {"minimal": "minimal", "full": "full_v1"}, "threshold": False,
           "out": {"minimal": RUNS_DIR / "dev_v1" / "minimal", "full": RUNS_DIR / "dev_v1" / "full"}},
    "v2": {"prompts": {"minimal": "minimal", "full": "full"}, "threshold": True,
           "out": {"minimal": RUNS_DIR / "dev_minimal", "full": RUNS_DIR / "dev"}},
}


MINILM_OUT = RUNS_DIR / "dev_minilm"
HASH_OUT = RUNS_DIR / "dev"


class AlertsDiffer(RuntimeError):
    """The MiniLM run raised other alerts than the hash run: a bug, since retrieval touches only notes."""


def rows_from_run(out_dir: Path, items: dict) -> list[Row]:
    rows = []
    for line in (out_dir / "results.jsonl").read_text(encoding="utf-8").splitlines():
        data = json.loads(line)
        res = ItemResult.model_validate(data["result"])
        item = items.get(res.item_id)
        if item is None:  # few-shot items are run but not scored
            continue
        usage: dict[str, Usage] = {}
        for call in data["model_calls"]:
            usage[call["model"]] = usage.get(call["model"], Usage()) + Usage(**call["usage"])
        rows.append(Row(item_id=res.item_id, date=item.date, gold=item.labels, triage=res.triage, links=res.links,
                        usage_by_model=usage, latency_ms=data["latency_ms"]))
    return rows


def budget_trips(out_dir: Path) -> int:
    trips = 0
    for line in (out_dir / "results.jsonl").read_text(encoding="utf-8").splitlines():
        res = json.loads(line)["result"]
        flags = (res.get("assessment") or {}).get("flags", [])
        trips += any("Budget exceeded" in f for f in flags)
        trips += bool(res["triage"].get("error") and "budget" in res["triage"]["error"])
    return trips


def cases_per_disruption(out_dir: Path, items: dict) -> dict[str, int]:
    cases = json.loads((out_dir / "cases.json").read_text(encoding="utf-8"))["cases"]
    out: dict[str, set] = {}
    for case in cases:
        if case["status"] == "merged":  # its alerts now belong to the older case it was merged into
            continue
        for event in case["history"]:
            item = items.get(event["item_id"])
            if item is not None and event["action"] == "opened":
                out.setdefault(item.disruption_id, set()).add(case["case_id"])
    return {d: len(c) for d, c in sorted(out.items())}


def _f(x, pct=False, d=2):
    if x is None:
        return "n/a"
    return f"{100 * x:.0f}%" if pct else f"{x:.{d}f}"


def write_report(summary: dict, n_items: int, excluded: list[str], statuses: list[str], version: str = "v2") -> Path:
    full = "full prompt v1" if version == "v1" else "full prompt v2, tuned on dev (`docs/prompt-changelog.md`)"
    threshold = ("without a relevance threshold" if version == "v1"
                 else "with the relevance threshold chosen in `eval/retrieval.md`")
    lines = [f"# Evaluation {version} on dev", "",
             f"Dev split, {n_items} scored items (D1, D4 and their distractors; few-shot items {', '.join(excluded)} "
             f"left out of the scores but run, so they can open cases), labels `{', '.join(statuses)}`. The whole "
             f"pipeline ran once per triage prompt, the one-line prompt and the {full}, with real models through the cache: Haiku 5.5 for triage and the exposure agent, "
             "Sonnet 5.5 for notes (alerts only). Retrieval used hybrid search with the HashEmbedder, "
             f"{threshold}, because the MiniLM download is blocked here (`docs/blocked.md`). Definitions: "
             "`eval/README.md` and `docs/decisions.md` section 8.", "",
             "| Metric | minimal | full |", "|---|---|---|"]
    m = {p: summary[p]["metrics"] for p in PROMPTS}

    def row(label, fn):
        lines.append(f"| {label} | {fn(m['minimal'], 'minimal')} | {fn(m['full'], 'full')} |")

    row("Relevance precision", lambda x, p: _f(x["relevance"]["precision"]))
    row("Relevance recall", lambda x, p: _f(x["relevance"]["recall"]))
    row("Relevance F1", lambda x, p: _f(x["relevance"]["f1"]))
    row("Event type accuracy (relevant items)", lambda x, p: _f(x["event_type"]["accuracy"], pct=True))
    row("Severity exact", lambda x, p: _f(x["severity"]["exact"], pct=True))
    row("Severity within one", lambda x, p: _f(x["severity"]["within_one"], pct=True))
    row("Linking F1, all IDs", lambda x, p: _f(x["linking"]["all"]["f1"]))
    row("Linking precision / recall", lambda x, p: f"{_f(x['linking']['all']['precision'])} / {_f(x['linking']['all']['recall'])}")
    row("Time to alert D1 (days)", lambda x, p: _f(x["alerting"]["disruptions"]["D1"]["time_to_alert_days"], d=0))
    row("D1 first signal alerted right", lambda x, p: "yes" if x["alerting"]["disruptions"]["D1"]["first_signal_ok"] else "no")
    row("Warning time D4 (days)", lambda x, p: _f(x["alerting"]["disruptions"]["D4"]["warning_time_days"], d=0))
    row("Alerts on D1 items", lambda x, p: str(x["alerting"]["disruptions"]["D1"]["alerts"]))
    row("Alerts on D4 items", lambda x, p: str(x["alerting"]["disruptions"]["D4"]["alerts"]))
    row("Cases opened per disruption", lambda x, p: ", ".join(f"{d} {n}" for d, n in summary[p]["cases"].items()) or "none")
    row("False alarms (alerts on distractors)", lambda x, p: str(x["alerting"]["false_alarms"]["count"]))
    row("False alarms per 100 distractors", lambda x, p: _f(x["alerting"]["false_alarms"]["per_100_distractors"], d=1))
    row("False alarms in D1 / D4 window", lambda x, p: f"{x['alerting']['false_alarms']['per_window']['D1']} / "
        f"{x['alerting']['false_alarms']['per_window']['D4']}")
    row("Budget trips", lambda x, p: str(summary[p]["budget_trips"]))
    row("Notes drafted", lambda x, p: str(summary[p]["citations"]["notes"]))
    row("Citations resolving / quotes matching", lambda x, p: f"{summary[p]['citations']['citations_resolved']} of "
        f"{summary[p]['citations']['citations']} / {summary[p]['citations']['quotes_ok']} of {summary[p]['citations']['options']}")
    for model in sorted({k for p in PROMPTS for k in m[p]["cost"]["by_model"]}):
        short = model.split(":")[-1]
        row(f"USD per item, {short}", lambda x, p, model=model: _f((x["cost"]["by_model"].get(model) or {}).get("usd_per_item"), d=5))
    row("USD per item, all models", lambda x, p: _f(x["cost"]["usd_per_item"], d=5))
    row("Tokens per item", lambda x, p: _f(x["cost"]["tokens_per_item"], d=0))
    row("Model latency per item (s)", lambda x, p: _f((x["cost"]["latency_ms_per_item"] or 0) / 1000, d=1))
    lines += ["", "False-alarm items: minimal " + (", ".join(m["minimal"]["alerting"]["false_alarms"]["items"]) or "none")
              + "; full " + (", ".join(m["full"]["alerting"]["false_alarms"]["items"]) or "none") + "."]
    path = HERE / "results" / f"dev_{version}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def read_alerts(out_dir: Path) -> list[dict]:
    return [json.loads(line) for line in (out_dir / "alerts.jsonl").read_text(encoding="utf-8").splitlines()]


API_ERROR = "API error"


def api_error_items(out_dir: Path) -> list[str]:
    """Items whose triage, stock check or note hit a model API error (a dead key, a network fault).

    A record run with any of these writes no report, so a failed run never counts as the one run of
    a split that runs once; the calls that worked are cached and replay on the next attempt.
    """
    ids = []
    for line in (out_dir / "results.jsonl").read_text(encoding="utf-8").splitlines():
        res = json.loads(line)["result"]
        texts = [res["triage"].get("error") or "", *((res.get("assessment") or {}).get("flags") or []),
                 (res.get("note") or {}).get("error") or ""]
        if any(API_ERROR.lower() in t.lower() for t in texts):
            ids.append(res["item_id"])
    return ids


def stop_on_api_errors(out_dir: Path, what: str) -> bool:
    """Print the API-error items of a run and say that nothing is written. True when there are any."""
    bad = api_error_items(out_dir)
    if bad:
        print(f"{len(bad)} items of {what} hit a model API error (for example {bad[0]}); nothing written. "
              "Fix the key and run again: the calls that worked are cached.")
    return bool(bad)


def alert_key(alert: dict) -> tuple:
    """What decides an alert: the item, the triage and the linked IDs. Notes and sources are left out."""
    t = alert["triage"]
    return (alert["item_id"], t["is_relevant"], t["severity"], t["event_type"],
            tuple(sorted(v for ids in alert["linked_ids"].values() for v in ids)))


def check_same_alerts(hash_alerts: list[dict], minilm_alerts: list[dict]) -> None:
    a, b = sorted(map(alert_key, hash_alerts)), sorted(map(alert_key, minilm_alerts))
    if a != b:
        only = sorted({k[0] for k in set(a) ^ set(b)})
        raise AlertsDiffer(f"The MiniLM run's alerts differ from the hash run's on {', '.join(only)}: a bug, "
                           "since retrieval only feeds the notes.")


def cited(alert: dict) -> frozenset[str]:
    """Clause IDs the note's options cite."""
    note = alert.get("note") or {}
    return frozenset(c for o in note.get("options") or [] for c in o.get("clause_ids") or [])


def same_clause_share(hash_alerts: list[dict], minilm_alerts: list[dict]) -> dict:
    """Share of alerts whose notes cite the same clause set under both embedders."""
    by_item = {a["item_id"]: a for a in hash_alerts}
    pairs = [(by_item[a["item_id"]], a) for a in minilm_alerts if a["item_id"] in by_item]
    same = sum(cited(h) == cited(m) for h, m in pairs)
    return {"notes": len(pairs), "same": same, "share": same / len(pairs) if pairs else None,
            "differ": sorted(m["item_id"] for h, m in pairs if cited(h) != cited(m))}


def sources_text(alert: dict) -> str:
    return "\n".join(f"[{s['n']}] {s['clause_id']} ({s['heading']}): {s['text']}" for s in alert.get("sources") or [])


def judge_alerts(alerts: list[dict], results: dict[str, dict]) -> dict[str, dict]:
    """Mean judge scores per judge and criterion over the drafted notes of a run."""
    out = {}
    for name in JUDGE_MODELS:
        scores = []
        for a in alerts:
            if not a.get("note") or a["note"].get("error"):
                continue
            res = results[a["item_id"]]
            assessment = Assessment.model_validate(res["assessment"]) if res.get("assessment") else None
            s = judge(name, sources_text(a), _exposure_text(assessment), a["note"])
            if s is not None:
                scores.append(s)
        out[name] = {c: (sum(getattr(s, c) for s in scores) / len(scores) if scores else None) for c in CRITERIA}
        out[name]["n"] = len(scores)
    return out


def results_by_item(out_dir: Path) -> dict[str, dict]:
    return {json.loads(line)["result"]["item_id"]: json.loads(line)["result"]
            for line in (out_dir / "results.jsonl").read_text(encoding="utf-8").splitlines()}


def write_minilm_report(cols: dict[str, dict], same: dict, n_items: int) -> list[str]:
    lines = ["# Evaluation v2 on dev, MiniLM against the hash stand-in", "",
             f"Dev split, {n_items} scored items, full prompt v2.1. The same pipeline twice: retrieval with the "
             "HashEmbedder (the recorded run, `data/runs/dev`) and with MiniLM (`all-MiniLM-L6-v2` via fastembed, "
             "`data/runs/dev_minilm`), each with its own relevance threshold (`eval/retrieval.md`). Retrieval only "
             "feeds the notes, so the alerts are identical (checked by the runner); what can differ is the notes. "
             "The test split stays closed: no MiniLM run on test, because the test split runs once.", "",
             "| Metric | hash (recorded) | MiniLM |", "|---|---|---|"]

    def row(label, fn):
        lines.append(f"| {label} | {fn(cols['hash'])} | {fn(cols['minilm'])} |")

    row("Relevance F1", lambda c: _f(c["metrics"]["relevance"]["f1"]))
    row("Alerts", lambda c: str(c["alerts"]))
    row("Notes drafted", lambda c: str(c["citations"]["notes"]))
    row("Citations resolving", lambda c: f"{c['citations']['citations_resolved']} of {c['citations']['citations']}")
    row("Quotes matching", lambda c: f"{c['citations']['quotes_ok']} of {c['citations']['options']}")
    for name in JUDGE_MODELS:
        for crit in CRITERIA:
            row(f"Judge {name}, {crit.replace('_', ' ')} (1 to 5)", lambda c, n=name, k=crit: _f(c["judges"][n][k]))
    lines += ["", f"Notes citing the same clause set under both embedders: {same['same']} of {same['notes']} "
              f"({_f(same['share'], pct=True)})" + (f"; different: {', '.join(same['differ'])}." if same["differ"]
                                                    else ".")]
    return lines


def run_minilm(args) -> int:
    """The --embedder fastembed run on dev, compared with the recorded hash run."""
    if args.version != "v2":
        print("--embedder fastembed runs with prompt v2.1 only (--version v2).")
        return 2
    dev = split_items(load_corpus(), "dev")
    scored = {i.id: i for i in dev if i.url not in FEW_SHOT_URLS}
    cache = ModelCache.for_split("dev", args.cache)
    clauses = clause_texts()
    maker = NoteMaker.from_docs(embedder="fastembed", note_variant="minilm")
    config = PipelineConfig(prompt="full", retrieve=maker.retrieve, write_note=maker.write_note)
    alerts, _ = run_pipeline(dev, cache, config, MINILM_OUT)
    if stop_on_api_errors(MINILM_OUT, "the MiniLM run"):
        return 1
    hash_alerts = read_alerts(HASH_OUT)
    check_same_alerts(hash_alerts, alerts)
    cols = {}
    with use_cache(cache):
        for name, out, run_alerts in (("hash", HASH_OUT, hash_alerts), ("minilm", MINILM_OUT, alerts)):
            cols[name] = {"metrics": evaluate(rows_from_run(out, scored), load_windows()), "alerts": len(run_alerts),
                          "citations": {k: v for k, v in check_alerts(run_alerts, clauses).items() if k != "rows"},
                          "judges": judge_alerts(run_alerts, results_by_item(out))}
    same = same_clause_share(hash_alerts, alerts)
    lines = write_minilm_report(cols, same, len(scored))
    (HERE / "results" / "dev_v2_minilm.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (HERE / "results" / "dev_v2_minilm.json").write_text(
        json.dumps(cols | {"same_clause_set": same, "api_calls": cache.api_calls}, indent=1, default=str) + "\n",
        encoding="utf-8")
    print(f"API calls {cache.api_calls}, cache hits {cache.hits}. Wrote dev_v2_minilm.md.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", choices=[m.value for m in CacheMode], default="replay")
    parser.add_argument("--version", choices=sorted(VERSIONS), default="v2")
    parser.add_argument("--embedder", choices=["hash", "fastembed"], default="hash")
    args = parser.parse_args(argv)
    version = VERSIONS[args.version]
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    from dotenv import load_dotenv

    load_dotenv()
    if args.embedder == "fastembed":
        return run_minilm(args)
    dev = split_items(load_corpus(), "dev")
    scored = {i.id: i for i in dev if i.url not in FEW_SHOT_URLS}
    excluded = sorted(i.id for i in dev if i.url in FEW_SHOT_URLS)
    cache = ModelCache.for_split("dev", args.cache)
    clauses = clause_texts()
    windows = load_windows()
    summary = {}
    for prompt in PROMPTS:
        maker = NoteMaker.from_docs() if version["threshold"] else NoteMaker.from_docs(min_cosine=None)
        config = PipelineConfig(prompt=version["prompts"][prompt], retrieve=maker.retrieve, write_note=maker.write_note)
        out = version["out"][prompt]
        alerts, _ = run_pipeline(dev, cache, config, out)
        rows = rows_from_run(out, scored)
        summary[prompt] = {"metrics": evaluate(rows, windows), "budget_trips": budget_trips(out),
                           "cases": cases_per_disruption(out, {i.id: i for i in dev}), "citations": check_alerts(alerts, clauses)}
        print(f"{prompt}: {len(alerts)} alerts")
    statuses = sorted({i.label_status for i in scored.values()})
    path = write_report(summary, len(scored), excluded, statuses, args.version)
    (HERE / "results" / f"dev_{args.version}.json").write_text(json.dumps(
        {p: {k: v for k, v in s.items() if k != "citations"} | {"citations": {k: v for k, v in s["citations"].items()
                                                                                 if k != "rows"}}
         for p, s in summary.items()}, indent=1, default=str) + "\n", encoding="utf-8")
    print(f"API calls {cache.api_calls}, cache hits {cache.hits}. Wrote {path}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
