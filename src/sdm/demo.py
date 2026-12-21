"""Keyless demo (plan 5f): replay D1 and D4 from the committed cache, no API key needed.

    uv run sdm demo

Runs the dev items of D1 (Renesas fire) and D4 (Red Sea) through the whole pipeline in
replay mode, so every model output comes from data/cache/dev.jsonl and no API call is made.
Writes data/runs/demo/ for the inbox and prints a short narrated run.
"""
import argparse
import os
from pathlib import Path

from sdm.cache import CacheMiss, ModelCache
from sdm.corpus import load_corpus, split_items
from sdm.mitigation import NoteMaker
from sdm.pipeline import RUNS_DIR, PipelineConfig, run_pipeline

DEMO_DISRUPTIONS = ("D1", "D4")


def run_demo(args: argparse.Namespace | None = None, out_dir: Path = RUNS_DIR / "demo") -> int:
    os.environ.pop("ANTHROPIC_API_KEY", None)  # prove the demo needs no key
    items = [i for i in split_items(load_corpus(), "dev") if i.disruption_id in DEMO_DISRUPTIONS]
    cache = ModelCache.for_split("dev", "replay")
    maker = NoteMaker.from_docs()
    config = PipelineConfig(retrieve=maker.retrieve, write_note=maker.write_note)
    try:
        alerts, cases = run_pipeline(items, cache, config, out_dir)
    except CacheMiss as err:
        print(f"The committed cache does not cover this demo: {err}")
        return 1
    print(f"Replayed {len(items)} news items on D1 and D4 with {cache.api_calls} API calls "
          f"({cache.hits} cached model outputs).\n")
    for alert in alerts:
        t = alert["triage"]
        report = (alert.get("exposure") or {}).get("report") or {}
        risk = report.get("total_revenue_at_risk_chf")
        risk_text = f", revenue at risk CHF {risk:,.0f}" if risk is not None else ""
        print(f"{alert['date']} {alert['alert_id']} severity {t['severity']} on "
              f"{', '.join(alert['linked_ids']['supplier_ids'] + alert['linked_ids']['site_ids'] + alert['linked_ids']['lane_ids'])}"
              f"{risk_text}, case {alert['case_id']}")
        if alert.get("note") and not alert["note"].get("error"):
            first = alert["note"]["options"][0] if alert["note"]["options"] else None
            if first:
                print(f"    note option 1 ({first['kind']}): {first['action'][:110]}")
    shown = [c for c in cases.cases if c.status != "merged"]  # merged cases live on in the older case
    print(f"\n{len(alerts)} alerts in {len(shown)} case{'' if len(shown) == 1 else 's'}; "
          + "; ".join(f"{c.case_id} {', '.join(c.entity_ids)} {c.status}"
                      + (f", partly recovered ({', '.join(c.recovered_entity_ids)})" if c.partly_recovered else "")
                      for c in shown))
    print(f"Output: {out_dir}. Open the app with: uv run streamlit run app/app.py "
          f"(it shows the committed runs, data/runs/dev and data/runs/test_final). Nothing is sent or ordered.")
    return 0
