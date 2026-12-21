"""The live week (docs/robustness-plan.md, decision 18): real news of November 2026 through `sdm run-item`.

    uv run python eval/run_live_week.py --run     # needs ANTHROPIC_API_KEY; runs the items not yet run
    uv run python eval/run_live_week.py           # writes eval/live.md from the committed runs, no model call

The items and what a careful analyst would expect are in eval/live_week.json, committed before the
run. Each item goes through the whole pipeline with the frozen prompts, exactly as a person would
paste it on the "Run it on new news" screen; the outputs land in data/runs/live/ and replay without
a key. The report lists every item with what was expected and what came out.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdm.cli import load_live  # noqa: E402
from sdm.cli import main as cli_main  # noqa: E402
from sdm.paths import DATA_DIR  # noqa: E402

HERE = Path(__file__).resolve().parent
PLAN = HERE / "live_week.json"
REPORT = HERE / "live.md"
RESULTS = HERE / "results" / "live_week.json"
LIVE_RUNS = DATA_DIR / "runs" / "live"


def outcome(run_dir: Path) -> dict | None:
    """What the pipeline concluded for the one item of a live run, or None when it has not run."""
    path = run_dir / "results.jsonl"
    if not path.exists():
        return None
    res = json.loads(path.read_text(encoding="utf-8").splitlines()[0])["result"]
    t = res["triage"]
    ids = sorted(v for group in (res.get("links") or {}).values() if isinstance(group, list) for v in group)
    cost = sum(a.get("cost_usd", 0.0) for a in map(json.loads, (run_dir / "alerts.jsonl").read_text(encoding="utf-8").splitlines())) \
        if (run_dir / "alerts.jsonl").exists() else 0.0
    return {"is_relevant": t["is_relevant"], "event_type": t.get("event_type"), "severity": t.get("severity"),
            "alert": bool(res["alert"]), "linked": ids, "error": t.get("error"), "alert_cost_usd": cost}


def verdict(expect: dict, got: dict | None) -> str:
    """'as expected', or what differs: relevance first, then the warning, then severity by more than one."""
    if got is None:
        return "not run"
    if got.get("error"):
        return "flagged"
    if got["is_relevant"] != expect["is_relevant"]:
        return "relevance differs"
    if got["alert"] != expect["alert"]:
        return "warning differs"
    if expect["severity"] is not None and got["severity"] is not None and abs(got["severity"] - expect["severity"]) > 1:
        return "severity differs"
    return "as expected"


def summarise(rows: list[dict]) -> dict:
    ran = [r for r in rows if r["got"] is not None]
    lookalikes = [r for r in ran if not r["expect"]["is_relevant"]]
    return {"items": len(rows), "ran": len(ran),
            "as_expected": sum(r["verdict"] == "as expected" for r in ran),
            "warnings": sum(r["got"]["alert"] for r in ran), "warnings_expected": sum(r["expect"]["alert"] for r in rows),
            "lookalikes": len(lookalikes), "false_alarms": sum(r["got"]["alert"] for r in lookalikes),
            "relevant_found": sum(r["got"]["is_relevant"] for r in ran if r["expect"]["is_relevant"]),
            "relevant": sum(r["expect"]["is_relevant"] for r in rows)}


def _label(d: dict) -> str:
    if not d["is_relevant"]:
        return "not relevant"
    text = f"{d.get('event_type') or 'relevant'}, severity {d.get('severity')}"
    return text + (", warning" if d["alert"] else ", no warning")


def render(plan: dict, rows: list[dict], s: dict) -> str:
    lines = [f"# {plan['title']}", "", plan["note"], "",
             f"**Result:** {s['ran']} of {s['items']} items run. {s['as_expected']} came out as expected. "
             f"{s['relevant_found']} of {s['relevant']} relevant items were recognised, {s['warnings']} "
             f"warning{'s' if s['warnings'] != 1 else ''} raised against {s['warnings_expected']} expected, "
             f"{s['false_alarms']} false alarm{'s' if s['false_alarms'] != 1 else ''} on {s['lookalikes']} look-alikes.", "",
             "| Item | Date | Source | Headline | Expected | What came out | Linked | Verdict |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        got = r["got"]
        lines.append(f"| {r['id'] or ''} | {r['date']} | {r['source']} | [{r['headline']}]({r['url']}) | {_label(r['expect'])} | "
                     f"{_label(got) if got else 'not run'} | {', '.join(got['linked']) if got and got['linked'] else ''} | {r['verdict']} |")
    if plan.get("after_the_run") and s["ran"]:
        lines += ["", plan["after_the_run"]]
    lines += ["", "## Why each outcome was expected", ""]
    lines += [f"- **{r['date']}, {r['source']}:** {r['expect']['why']}" for r in rows]
    lines += ["", "Run it again without a key: the outputs are in `data/runs/live/` and show on the app's "
              "\"Run it on new news\" screen.", ""]
    return "\n".join(lines)


def collect(plan: dict) -> list[dict]:
    by_url = {item.url: item.id for item in load_live()}
    rows = []
    for item in plan["items"]:
        live_id = by_url.get(item["url"])
        got = outcome(LIVE_RUNS / live_id) if live_id else None
        rows.append({**{k: item[k] for k in ("date", "source", "url", "headline")}, "id": live_id,
                     "expect": item["expect"], "got": got, "verdict": verdict(item["expect"], got)})
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", action="store_true", help="run the items that have not run yet (needs the API key)")
    args = parser.parse_args(argv)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    if args.run:
        done = {item.url for item in load_live()}
        for item in sorted(plan["items"], key=lambda i: i["date"]):
            if item["url"] in done:
                continue
            code = cli_main(["run-item", "--url", item["url"], "--headline", item["headline"], "--date", item["date"],
                             "--summary", item["summary"], "--source", item["source"]])
            if code != 0:
                print(f"stopped at {item['url']}: run-item returned {code}")
                return code
    rows = collect(plan)
    s = summarise(rows)
    REPORT.write_text(render(plan, rows, s), encoding="utf-8")
    RESULTS.write_text(json.dumps({"summary": s, "rows": rows}, indent=1) + "\n", encoding="utf-8")
    print(f"{s['ran']} of {s['items']} run, {s['as_expected']} as expected, {s['warnings']} warnings, {s['false_alarms']} false alarms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
