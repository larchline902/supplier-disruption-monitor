"""Business value per disruption (plan 6b): warning days times revenue per day at risk, against
the cost of the alerts in API spend and analyst minutes.

    uv run python eval/value.py

Reads the frozen-system runs (data/runs/dev for D1 and D4, data/runs/test_final for D2, D3
and D5) and their scores (eval/results/dev_v2.json, test_final.json). Writes eval/value.md.

Method, with every assumption named in ASSUMPTIONS:
- First alert: the first alert on the right entity (eval/metrics.py), scored items only.
- Warning days: official impact date minus first alert date (negative: the alert came later).
- Days gained: against a team that reads the news in a weekly review, so it acts on average
  MANUAL_LAG_DAYS after the official impact date. Days gained = official impact + lag - first
  alert, at least 0.
- Revenue per day at risk: from the alert of that disruption with the highest revenue at risk,
  the annual revenue / 365 of the products that run out of cover (gap days > 0). Zero when
  cover absorbs the event, which is the honest result for a reroute.
- Value of the days gained: per product, min(days gained, its gap days) times its revenue per
  day, summed; an upper bound that assumes the team can turn each day of notice into a day of supply (allocation,
  spot buys, re-planning). Also shown at gross margin.
- Cost: API spend of all items of the disruption in the run, plus ANALYST_MINUTES per alert.
"""
import csv
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.metrics import load_windows  # noqa: E402
from sdm.company import default_company  # noqa: E402
from sdm.corpus import load_corpus  # noqa: E402
from sdm.exposure import compute_exposure  # noqa: E402
from sdm.paths import DATA_DIR  # noqa: E402

HERE = Path(__file__).resolve().parent
MANUAL_LAG_DAYS = 3.5
ANALYST_MINUTES = 10
ANALYST_CHF_PER_HOUR = 90.0
CHF_PER_USD = 0.85
ASSUMPTIONS = [
    f"Without the monitor the team reads supplier news in a weekly review, so it acts on average "
    f"{MANUAL_LAG_DAYS} days after the official impact date.",
    f"An analyst spends {ANALYST_MINUTES} minutes per alert (read, check, approve or reject) at CHF "
    f"{ANALYST_CHF_PER_HOUR:.0f} per hour, loaded.",
    f"USD 1 = CHF {CHF_PER_USD}.",
    "Each day of notice can be turned into a day of supply (allocation request, spot buy, re-planning) up to the "
    "gap; the value is therefore an upper bound, shown at revenue and at gross margin.",
]
# Scenario: the same exposure rules with a longer outage, for the events that can outlast cover
# (a site or a commodity, not a reroute). The entities are the ones the alerts linked.
SCENARIOS = {"D1": {"site_ids": ["SS01"]}, "D3": {"site_ids": ["SS02", "SS03"]},
             "D5": {"supplier_ids": ["S05", "S06", "S07"]}}
SCENARIO_OUTAGES = (90, 120)
RUNS = {"D1": ("dev", "dev_v2.json"), "D4": ("dev", "dev_v2.json"),
        "D2": ("test_final", "test_final.json"), "D3": ("test_final", "test_final.json"),
        "D5": ("test_final", "test_final.json")}


def days_gained(first_alert: date | None, official_impact: date, lag: float = MANUAL_LAG_DAYS) -> float:
    if first_alert is None:
        return 0.0
    return max(0.0, (official_impact - first_alert).days + lag)


def gap_exposure(alerts: list[dict], margins: dict[str, float]) -> dict:
    """From the alert with the highest revenue at risk: the products with a gap, each with its gap
    days and revenue and margin per day, and the totals."""
    best, best_total = None, -1.0
    for a in alerts:
        report = ((a.get("exposure") or {}).get("report")) or {}
        total = report.get("total_revenue_at_risk_chf", 0.0)
        if total > best_total:
            best, best_total = report, total
    short = [{"product_id": p["product_id"], "gap_days": p["gap_days"],
              "revenue_per_day_chf": p["annual_revenue_chf"] / 365,
              "margin_per_day_chf": p["annual_revenue_chf"] / 365 * margins.get(p["product_id"], 0)}
             for p in (best or {}).get("products", []) if p["gap_days"] > 0]
    return {"alert_revenue_at_risk_chf": max(best_total, 0.0), "short": short,
            "products_short": [p["product_id"] for p in short],
            "gap_days": max((p["gap_days"] for p in short), default=0),
            "revenue_per_day_chf": sum(p["revenue_per_day_chf"] for p in short),
            "margin_per_day_chf": sum(p["margin_per_day_chf"] for p in short)}


def value_of_days(gained: float, short: list[dict]) -> tuple[float, float]:
    """Revenue and margin protected if each day of notice saves a day of each product's gap."""
    return (sum(min(gained, p["gap_days"]) * p["revenue_per_day_chf"] for p in short),
            sum(min(gained, p["gap_days"]) * p["margin_per_day_chf"] for p in short))


def value_row(disruption_id: str, first_alert: date | None, official_impact: date, alerts: list[dict],
              api_usd: float, margins: dict[str, float]) -> dict:
    gained = days_gained(first_alert, official_impact)
    exp = gap_exposure(alerts, margins)
    value_revenue, value_margin = value_of_days(gained, exp["short"])
    api_chf = api_usd * CHF_PER_USD
    analyst_chf = len(alerts) * ANALYST_MINUTES / 60 * ANALYST_CHF_PER_HOUR
    return {"disruption_id": disruption_id,
            "first_alert": first_alert.isoformat() if first_alert else None,
            "official_impact": official_impact.isoformat(),
            "warning_days": (official_impact - first_alert).days if first_alert else None,
            "days_gained": gained, **exp, "value_revenue_chf": value_revenue, "value_margin_chf": value_margin,
            "alerts": len(alerts), "api_chf": api_chf, "analyst_chf": analyst_chf, "cost_chf": api_chf + analyst_chf}


def load_margins() -> dict[str, float]:
    with open(DATA_DIR / "company" / "products.csv", newline="", encoding="utf-8") as f:
        return {r["product_id"]: float(r["gross_margin_pct"]) / 100 for r in csv.DictReader(f)}


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _chf(x: float) -> str:
    if abs(x) >= 1e5:
        return f"{x / 1e6:.1f}m"
    return f"{x:,.2f}" if 0 < abs(x) < 10 else f"{x:,.0f}"


def scenario_rows(rows: list[dict], margins: dict[str, float]) -> list[dict]:
    """Value of the days gained if the outage had lasted SCENARIO_OUTAGES days."""
    company = default_company()
    out = []
    for r in rows:
        if r["disruption_id"] not in SCENARIOS:
            continue
        for outage in SCENARIO_OUTAGES:
            report = compute_exposure(company, outage_days=outage, **SCENARIOS[r["disruption_id"]])
            exp = gap_exposure([{"exposure": {"report": report.model_dump(mode="json")}}], margins)
            value_revenue, value_margin = value_of_days(r["days_gained"], exp["short"])
            out.append({"disruption_id": r["disruption_id"], "outage_days": outage, "days_gained": r["days_gained"],
                        **exp, "value_revenue_chf": value_revenue, "value_margin_chf": value_margin})
    return out


def main() -> int:
    windows, margins = load_windows(), load_margins()
    corpus = {i.id: i for i in load_corpus()}
    rows = []
    for d, (run, scores) in RUNS.items():
        run_dir, score_path = DATA_DIR / "runs" / run, HERE / "results" / scores
        if not run_dir.exists() or not score_path.exists():
            print(f"{d}: {run_dir.name} or {score_path.name} missing; skipped")
            continue
        entry = json.loads(score_path.read_text(encoding="utf-8"))["full"]["metrics"]["alerting"]["disruptions"].get(d, {})
        first = date.fromisoformat(entry["first_alert_date"]) if entry.get("first_alert_date") else None
        alerts = [a for a in read_jsonl(run_dir / "alerts.jsonl") if corpus[a["item_id"]].disruption_id == d]
        api_usd = sum(i["cost_usd"] for i in read_jsonl(run_dir / "items.jsonl")
                      if corpus[i["item_id"]].disruption_id == d)
        rows.append(value_row(d, first, windows[d].official_impact, alerts, api_usd, margins))
    lines = ["# Business value per disruption (plan 6b)", "",
             "Warning days times revenue per day at risk, against the cost of the alerts. The frozen system (prompt "
             "v2, whole pipeline): D1 and D4 from the dev run, D2, D3 and D5 from the one final test run. Method and "
             "code: `eval/value.py`.", "", "Assumptions:", ""] + [f"- {a}" for a in ASSUMPTIONS] + [
             "", "| Disruption | First alert | Official impact | Warning days | Days gained | Products short (longest gap) "
             "| Revenue per day at risk (CHF) | Value of days gained, revenue / margin (CHF) | Alerts | Cost, API + "
             "analyst (CHF) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        short = f"{', '.join(r['products_short'])} ({r['gap_days']} days)" if r["products_short"] else "none, cover holds"
        lines.append(f"| {r['disruption_id']} | {r['first_alert'] or 'no alert'} | {r['official_impact']} | "
                     f"{'n/a' if r['warning_days'] is None else r['warning_days']} | {r['days_gained']:.1f} | {short} | "
                     f"{_chf(r['revenue_per_day_chf'])} | {_chf(r['value_revenue_chf'])} / {_chf(r['value_margin_chf'])} | "
                     f"{r['alerts']} | {_chf(r['api_chf'])} + {_chf(r['analyst_chf'])} |")
    total_value = sum(r["value_margin_chf"] for r in rows)
    total_cost = sum(r["cost_chf"] for r in rows)
    lines += ["", f"Across the five disruptions: value of the days gained CHF {_chf(sum(r['value_revenue_chf'] for r in rows))} "
              f"at revenue, CHF {_chf(total_value)} at gross margin, against CHF {_chf(total_cost)} of API spend and "
              "analyst time for every item and alert of those disruptions.",
              "",
              "Reading the table: where cover absorbs the event (a reroute adds 12 days, every part has more cover), the "
              "value of early notice is not avoided lost sales but a calm, documented decision, and the table shows 0. "
              "The value sits in the site and commodity events whose outage exceeds cover. The numbers are an upper "
              "bound on a fictional company; they show the order of magnitude, not a forecast."]
    scenarios = scenario_rows(rows, margins)
    lines += ["", "## Scenario: a longer outage", "",
              "The alerts above value each event with the outage the exposure agent read from the news at the time "
              "(30 to 60 days for the rare-earth controls, which stays inside cover). If the outage had run longer, the "
              "same exposure rules (`src/sdm/exposure.py`, with qualified alternatives capping the outage after their "
              "qualification time) give:", "",
              "| Disruption | Outage (days) | Days gained | Products short (longest gap) | Revenue per day at risk (CHF) | "
              "Value of days gained, revenue / margin (CHF) | Revenue at risk without action (CHF) |",
              "|---|---|---|---|---|---|---|"]
    for r in scenarios:
        short = f"{', '.join(r['products_short'])} ({r['gap_days']} days)" if r["products_short"] else "none, cover holds"
        lines.append(f"| {r['disruption_id']} | {r['outage_days']} | {r['days_gained']:.1f} | {short} | "
                     f"{_chf(r['revenue_per_day_chf'])} | {_chf(r['value_revenue_chf'])} / {_chf(r['value_margin_chf'])} | "
                     f"{_chf(r['alert_revenue_at_risk_chf'])} |")
    lines += ["", "With the rare-earth controls, 64.5 days gained cover the whole gap of a 120-day stop: the monitor's "
              "warning is worth the full revenue at risk, if the team uses it to qualify the second magnet sources "
              "and build stock. For the sudden events the gain is little more than the manual reading lag: 3.5 to 4.5 days."]
    (HERE / "value.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (HERE / "results" / "value.json").write_text(json.dumps({"alerts": rows, "scenarios": scenarios}, indent=1) + "\n",
                                                 encoding="utf-8")
    print(f"{len(rows)} disruptions. Wrote eval/value.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
