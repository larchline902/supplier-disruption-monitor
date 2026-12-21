"""Preview the fresh Gemini trial offline. Only --run sends the articles to Gemini."""
import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from eval.check_citations import check_alerts, clause_texts  # noqa: E402
from sdm.cli import load_live, make_live_item  # noqa: E402
from sdm.cli import main as cli_main  # noqa: E402
from sdm.paths import DATA_DIR  # noqa: E402
from sdm.providers import PROVIDERS  # noqa: E402

PLAN = Path(__file__).with_name("gemini_fresh.json")
OUTPUT = ROOT / ".cache" / "gemini-fresh"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def url_key(url: str) -> tuple[str, str, str]:
    parts = urlsplit(url)
    return parts.netloc.lower().removeprefix("www."), parts.path.rstrip("/"), parts.query


def validate_plan(plan: dict) -> None:
    if plan["model"] != PROVIDERS["gemini"].model:
        raise ValueError("The planned model differs from the app's Gemini model.")
    seen = {url_key(row["url"]) for file in (DATA_DIR / "corpus").glob("*.jsonl")
            for row in read_jsonl(file) if row.get("url")}
    for item in plan["items"]:
        key = url_key(item["url"])
        if key in seen:
            raise ValueError(f"{item['id']} repeats an existing article URL.")
        checked = make_live_item(item["url"], item["headline"], item["date"], item["summary"], item["source"],
                                 existing=[], corpus=[])
        if isinstance(checked, str):
            raise ValueError(f"{item['id']}: {checked}")
        seen.add(key)


def outcome(run: Path, expected: dict, model: str, clauses: dict[str, str]) -> dict:
    row, = read_jsonl(run / "results.jsonl")
    result = row["result"]
    triage = result["triage"]
    affected = ((result.get("assessment") or {}).get("report") or {}).get("affected_parts", [])
    got = {"is_relevant": triage["is_relevant"], "event_type": triage["event_type"], "alert": result["alert"],
           "severity": triage["severity"], "affected_parts": sorted(part["part_id"] for part in affected),
           "linked_ids": sorted({value for key in ("supplier_ids", "site_ids", "lane_ids")
                                 for value in result["links"][key]})}
    item_log, = read_jsonl(run / "items.jsonl")
    got["estimated_cost_usd"] = item_log["cost_usd"]
    got["flags"] = item_log["flags"]
    got["models"] = sorted({call["model"] for call in row["model_calls"]})
    alerts = read_jsonl(run / "alerts.jsonl")
    differences = [field for field in ("is_relevant", "event_type", "alert") if got[field] != expected[field]]
    for field in ("linked_ids", "affected_parts"):
        if expected[field] is not None and set(expected[field]) != set(got[field]):
            differences.append(field)
    if got["models"] != [model]:
        differences.append("model")
    if expected["alert"]:
        citation = check_alerts(alerts, clauses)
        got["cited_options"] = citation["options"]
        if citation["notes_all_valid"] != 1 or citation["options_only_superseded"]:
            differences.append("cited draft")
    return {"observed": got, "differences": differences}


def run_trial(plan: dict) -> int:
    load_dotenv(ROOT / ".env")
    if not os.environ.get("GOOGLE_API_KEY", "").strip():
        print("Set GOOGLE_API_KEY in the project's .env before running the trial.")
        return 2
    os.environ["SDM_PROVIDER"] = "gemini"
    OUTPUT.mkdir(parents=True, exist_ok=True)
    snapshot = OUTPUT / "plan.json"
    if snapshot.exists() and json.loads(snapshot.read_text(encoding="utf-8")) != plan:
        print("The trial already has a saved plan. Restore that plan before resuming.")
        return 2
    snapshot.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    live = OUTPUT / "items.jsonl"
    runs = OUTPUT / "runs"
    completed = {item.url: item.id for item in load_live(live)}
    code = 0
    for item in plan["items"]:
        if item["url"] in completed:
            continue
        article = [value for name in ("url", "headline", "date", "summary", "source")
                   for value in (f"--{name}", item[name])]
        code = cli_main(["run-item", *article, "--live-path", str(live), "--runs-dir", str(runs),
                         "--cache-dir", str(OUTPUT / "cache")])
        if code:
            print(f"Stopped at {item['id']} (exit {code}).")
            break
    completed = {item.url: item.id for item in load_live(live)}
    clauses = clause_texts()
    rows = []
    for item in plan["items"]:
        result = {"observed": None, "differences": []}
        if live_id := completed.get(item["url"]):
            result = outcome(runs / "live" / live_id, item["expect"], plan["model"], clauses)
        rows.append({**item, **result})
        status = "pending"
        if result["observed"]:
            status = ", ".join(result["differences"]) or "as expected"
        print(f"{item['id']}: {status}")
    report = OUTPUT / "results.json"
    report.write_text(json.dumps({"model": plan["model"], "items": rows}, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(f"Report: {report.relative_to(ROOT)}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="make live Gemini calls for pending articles")
    args = parser.parse_args(argv)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    validate_plan(plan)
    if args.run:
        return run_trial(plan)
    print(f"Offline preview for {plan['model']}")
    for item in plan["items"]:
        exp = item["expect"]
        state = "alert" if exp["alert"] else "watch" if exp["is_relevant"] else "quiet"
        print(f"{item['id']} [{state}] {item['headline']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
