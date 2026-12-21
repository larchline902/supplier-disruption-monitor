"""Business case for a deployment at Talgrat, in the shape taught in the AI transformation
lectures: costs by phase, benefits mapped to the KPIs, break-even and cumulative cash.

    uv run python eval/business_case.py

Reads eval/results/value.json (what the days gained are worth, from the frozen-system runs)
and writes eval/business_case.md and eval/results/business_case.json. No model is called.

Every figure that is not measured is an assumption named below. Talgrat is invented, so the
francs show the order of magnitude, not a forecast.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "src"))

from sdm.company import Company, default_company  # noqa: E402

# Rates and prices, CHF (assumptions for a company of Talgrat's size, not quotes)
DAY_INTERNAL = 800          # a loaded internal day (CHF 100 an hour)
DAY_EXTERNAL = 1_400        # a day of an outside integrator
FTE_PER_YEAR = 150_000      # a loaded supply chain analyst
FEED_PER_YEAR = 15_000      # one licensed news feed
HOSTING_PER_YEAR = 3_000
ANALYST_CHF_PER_HOUR = 90.0
ITEMS_PER_DAY = 1_000
USD_PER_ITEM = 0.0065       # measured on dev, all models (eval/results/dev_v2.md)
CHF_PER_USD = 0.85
API_PER_YEAR = round(ITEMS_PER_DAY * 365 * USD_PER_ITEM * CHF_PER_USD, -3)

# One-off costs by phase: each line is a quantity times a rate, so a reader can change one and rerun
ONE_OFF_PARTS = {
    "MVP build (this project)": [
        ("one engineer for six weeks: 30 days at CHF 800", 30 * DAY_INTERNAL)],
    "Pilot, 3 months in shadow mode next to the weekly review": [
        ("an analyst compares it with the weekly review one day a week: 13 days at CHF 800", 13 * DAY_INTERNAL),
        ("engineering support: 10 days at CHF 800", 10 * DAY_INTERNAL),
        ("news feed licence for a quarter", FEED_PER_YEAR / 4),
        ("hosting and model API for a quarter", (HOSTING_PER_YEAR + API_PER_YEAR) / 4)],
    "Productization (ERP master data link, sign-on, logging)": [
        ("an integrator: 30 days at CHF 1,400", 30 * DAY_EXTERNAL),
        ("internal IT and security review: 20 days at CHF 800", 20 * DAY_INTERNAL)],
}
ONE_OFF = {name: sum(value for _, value in parts) for name, parts in ONE_OFF_PARTS.items()}
# Running costs per year (the model spend is measured per item)
RUN_PARTS = {
    "Licensed news feed": ("one licence", FEED_PER_YEAR),
    "Owner of the inbox and the playbooks": (f"0.1 FTE at CHF {FTE_PER_YEAR:,}", 0.1 * FTE_PER_YEAR),
    "Hosting and model API": (f"hosting CHF {HOSTING_PER_YEAR:,}; {ITEMS_PER_DAY:,} items a day at the measured "
                              f"USD {USD_PER_ITEM} is CHF {API_PER_YEAR:,.0f}", HOSTING_PER_YEAR + API_PER_YEAR),
    "Review of warnings": ("100 a year, 10 minutes each, CHF 90 an hour", 100 * 10 / 60 * ANALYST_CHF_PER_HOUR),
}
RUN_PER_YEAR = {name: value for name, (_, value) in RUN_PARTS.items()}
MANUAL_WATCH_HOURS_PER_WEEK = 5      # the team's news reading today, to confirm with a practitioner
WORKING_WEEKS = 46
HORIZON_YEARS = 3
REALISED_SHARE = 0.5                 # base case: half of the days gained become days of supply
EVENT_YEAR = 2                       # the year in which the scenarios place one event
REPLAY_YEARS = 5                     # the replay covers disruptions from 2021 to 2025
# The bankable route: earlier warning shortens the time to react, so less buffer stock gives the same cover
CARRYING_RATE = 0.20                 # of inventory value a year; planning range 20 to 30%, realised medians near 10%
CARRYING_RATE_LOW, CARRYING_RATE_HIGH = 0.10, 0.30
STOCK_DAYS_BANKED = 2                # days of buffer stock released; below the smallest gain measured (2.5 days)
# What a company can buy instead (list prices on vendor comparison sites, Nov 2026; quotes needed)
PLATFORM_USD_PER_YEAR = (16_800, 80_000)
EVIDENCE = [
    ("Reaction speed decides who gets the parts",
     "March 2000, a fire at a Philips chip plant that supplied both Nokia and Ericsson. Nokia was on the case "
     "within days and checked daily instead of weekly; its production stayed on target. Ericsson's senior "
     "managers were briefed in early April; the company put the lost sales at USD 400m or more and left handset "
     "manufacturing the next year.",
     "Wall Street Journal, 29 Jan 2001, 'Trial by Fire'"),
    ("Detection time is part of recovery time",
     "In the time-to-recover and time-to-survive model used at Ford, a company is safe while its stock outlasts "
     "the time to recover. Hearing earlier shortens the time to recover day for day, so the same cover needs "
     "less stock.",
     "Simchi-Levi, Schmidt and Wei, Harvard Business Review, 2014"),
    ("Long disruptions are regular",
     "Experts in four industries expect a disruption of a month or longer every 3.7 years.",
     "McKinsey Global Institute, 2020"),
]
SURVEY_INTERVAL_YEARS = 3.7          # McKinsey Global Institute 2020: a disruption of a month or longer
# Who is involved in a deployment (the brief asks for the stakeholders)
STAKEHOLDERS = [
    ("Sponsor", "Head of supply chain", "owns the budget line and the four KPI targets"),
    ("Users", "The six people in purchasing who read supplier news today", "read the briefs instead of the news"),
    ("Approver", "The buyer responsible for the part", "approves, edits or rejects each brief; nothing is sent without it"),
    ("IT", "ERP and identity team", "the master data link, sign-on and logging in productization"),
    ("Decision at the gate", "CFO", "compares the pilot's KPI results with other funding requests after three months"),
    ("Not involved", "Suppliers and carriers", "the system contacts no one and places no orders"),
]
ASSUMPTIONS = [
    f"Costs are built up from days and rates in the cost table: an internal day at CHF {DAY_INTERNAL:,}, an "
    f"integrator day at CHF {DAY_EXTERNAL:,}. They are our estimates for a company of Talgrat's size, not quotes.",
    f"Today the team of six spends {MANUAL_WATCH_HOURS_PER_WEEK} hours a week in total on supplier news "
    f"(Google Alerts, trade press), {WORKING_WEEKS} weeks a year at CHF {ANALYST_CHF_PER_HOUR:.0f} an hour; "
    "the monitor replaces that reading. To confirm with a practitioner.",
    "Without the monitor the team acts on average 3.5 days after the official impact date (weekly review), "
    "as in eval/value.md.",
    f"Base case: {REALISED_SHARE:.0%} of the days gained become days of supply (allocation, spot buys, "
    "re-planning), because in a shortage every customer asks the supplier at once and spare parts are scarce. "
    "The upper case uses all of them.",
    f"The scenarios place one event that outlasts stock in year {EVENT_YEAR} of {HORIZON_YEARS}. A survey by the "
    "McKinsey Global Institute (2020) puts disruptions of a month or longer at one every 3.7 years; in our "
    "replay one of five disruptions between 2021 and 2025 outlasted Talgrat's stock.",
    "Benefits are counted at gross margin, not revenue. Lower safety stock is not counted.",
]


def efficiency_per_year() -> float:
    """Value of the manual news reading the monitor replaces, CHF a year."""
    return MANUAL_WATCH_HOURS_PER_WEEK * WORKING_WEEKS * ANALYST_CHF_PER_HOUR


def total_cost(years: int = HORIZON_YEARS) -> float:
    """One-off costs plus the running costs of the given number of years."""
    return sum(ONE_OFF.values()) + years * sum(RUN_PER_YEAR.values())


def break_even_days(margin_per_day: float, years: int = HORIZON_YEARS) -> float:
    """Days of supply the monitor must gain, once, to pay for itself over the horizon."""
    if margin_per_day <= 0:
        raise ValueError("margin per day must be positive")
    return total_cost(years) / margin_per_day


def cumulative_cash(event_value: float = 0.0, event_year: int = EVENT_YEAR, years: int = HORIZON_YEARS,
                    saving_per_year: float = 0.0) -> list[float]:
    """Cumulative cash at the end of year 0 (build, pilot, productization) and of each run year.

    saving_per_year is a further yearly saving, such as the carrying cost of buffer stock released."""
    net_run = efficiency_per_year() - sum(RUN_PER_YEAR.values()) + saving_per_year
    cash = [-float(sum(ONE_OFF.values()))]
    for year in range(1, years + 1):
        cash.append(cash[-1] + net_run + (event_value if year == event_year else 0.0))
    return cash


def payback_year(cash: list[float]) -> int | None:
    """First year whose cumulative cash is not negative, or None inside the horizon."""
    return next((year for year, value in enumerate(cash) if value >= 0), None)


def max_cash_out(cash: list[float]) -> float:
    """The lowest point of the cumulative cash: the most the company has paid in before money comes back."""
    return min(cash)


def break_even_interval_years(event_value: float, years: int = HORIZON_YEARS) -> float:
    """How often an event of this value has to come for the monitor to pay for itself: once every N years.

    Over the horizon a quiet monitor ends at cumulative_cash(0)[-1]; an event every N years brings in
    event_value * years / N. Break-even is where the two cancel.
    """
    quiet_end = cumulative_cash(0.0, years=years)[-1]
    return math.inf if quiet_end >= 0 else event_value * years / -quiet_end


def expected_net(event_value: float, interval_years: float, years: int = HORIZON_YEARS) -> float:
    """Expected cash at the end of the horizon when such an event comes on average once every interval_years."""
    if interval_years <= 0:
        raise ValueError("interval must be positive")
    return cumulative_cash(0.0, years=years)[-1] + event_value * years / interval_years


def annual_usage(company: Company) -> dict[str, float]:
    """Units of each part used in a year, through the two-level bill of materials."""
    usage: dict[str, float] = {}

    def add(parent_id: str, units: float) -> None:
        for line in company.bom:
            if line.parent_id == parent_id:
                usage[line.child_id] = usage.get(line.child_id, 0.0) + units * line.qty_per_parent
                add(line.child_id, units * line.qty_per_parent)

    for product in company.products.values():
        add(product.product_id, product.annual_units)
    return usage


def stock_value_per_day(company: Company) -> float:
    """What one day of stock of every purchased part is worth: yearly usage times unit cost, over 365 days."""
    return sum(units * company.parts[part_id].unit_cost_chf for part_id, units in annual_usage(company).items()) / 365


def break_even_stock_days(carry_per_day_year: float, years: int = HORIZON_YEARS) -> float:
    """Days of buffer stock to release so that the monitor pays for itself over the horizon with no event."""
    if carry_per_day_year <= 0:
        raise ValueError("carrying cost per day must be positive")
    return -cumulative_cash(0.0, years=years)[-1] / (years * carry_per_day_year)


def chance_of_event(per_year: float, years: int) -> float:
    """Chance of at least one event in the given years, when each year has the same independent chance."""
    return 1 - (1 - per_year) ** years


def net_after(margin_per_day: float, *, years: int = HORIZON_YEARS, events: int = 0, days_gained: float = 0.0,
              share: float = REALISED_SHARE, reading_hours: float = MANUAL_WATCH_HOURS_PER_WEEK,
              feed: float = FEED_PER_YEAR, stock_days: float = 0.0, carry_per_day_year: float = 0.0) -> float:
    """Cash after the horizon for one set of assumptions; the sensitivity table changes one at a time.

    With stock released, the days an event gains first make up for the missing stock."""
    run = sum(RUN_PER_YEAR.values()) - FEED_PER_YEAR + feed
    reading = reading_hours * WORKING_WEEKS * ANALYST_CHF_PER_HOUR
    per_event = (days_gained * share - stock_days) * margin_per_day
    return (-sum(ONE_OFF.values()) + years * (reading + stock_days * carry_per_day_year - run) + events * per_event)


def build(value: dict, company: Company | None = None) -> dict:
    company = default_company() if company is None else company
    d1 = next(r for r in value["alerts"] if r["disruption_id"] == "D1")
    d5_tail = next(s for s in value["scenarios"] if s["disruption_id"] == "D5" and s["outage_days"] == 120)
    event_upper, margin_day = d1["value_margin_chf"], d1["margin_per_day_chf"]
    event_base = REALISED_SHARE * event_upper
    outlasted = sum(1 for r in value["alerts"] if r["gap_days"] > 0)      # replayed events that outran stock
    observed = REPLAY_YEARS / outlasted if outlasted else None
    per_year = outlasted / REPLAY_YEARS
    quick = sorted(r["days_gained"] for r in value["alerts"] if r["days_gained"] < 30)   # all but the slow export ban
    # The bankable route: buffer stock released, valued from the company's own parts and bill of materials
    stock_day = stock_value_per_day(company)
    carry_day = stock_day * CARRYING_RATE
    banked = STOCK_DAYS_BANKED * carry_day
    stock_event = (REALISED_SHARE * d1["days_gained"] - STOCK_DAYS_BANKED) * margin_day
    scenarios = {
        "no_event": cumulative_cash(0.0),
        "one_event_base": cumulative_cash(event_base),
        "one_event_upper": cumulative_cash(event_upper),
        "stock_route": cumulative_cash(0.0, saving_per_year=banked),
        "stock_route_one_event": cumulative_cash(stock_event, saving_per_year=banked),
    }
    quiet_end = scenarios["no_event"][-1]

    def net(**kw) -> float:
        return net_after(margin_day, **kw)

    fire = {"events": 1, "days_gained": d1["days_gained"]}
    stock = {"stock_days": STOCK_DAYS_BANKED, "carry_per_day_year": carry_day}
    sensitivity = [
        {"route": "protection", "assumption": "Days gained on the event",
         "cases": [["2.5", net(**fire | {"days_gained": 2.5})], ["3.5", net(**fire)], ["4.5", net(**fire | {"days_gained": 4.5})]]},
        {"route": "protection", "assumption": "Share of the days turned into parts",
         "cases": [["25%", net(**fire, share=0.25)], ["50%", net(**fire)], ["100%", net(**fire, share=1.0)]]},
        {"route": "protection", "assumption": "Hours of news reading replaced a week",
         "cases": [["0", net(**fire, reading_hours=0)], ["5", net(**fire)], ["10", net(**fire, reading_hours=10)]]},
        {"route": "protection", "assumption": "News feed licence a year",
         "cases": [["CHF 30k", net(**fire, feed=30_000)], ["CHF 15k", net(**fire)], ["CHF 5k", net(**fire, feed=5_000)]]},
        {"route": "stock", "assumption": "Carrying cost of stock a year",
         "cases": [[f"{rate:.0%}", net(stock_days=STOCK_DAYS_BANKED, carry_per_day_year=stock_day * rate)]
                   for rate in (CARRYING_RATE_LOW, CARRYING_RATE, CARRYING_RATE_HIGH)]},
        {"route": "stock", "assumption": "Days of buffer stock released",
         "cases": [[str(days), net(stock_days=days, carry_per_day_year=carry_day)] for days in (1, 2, 3)]},
    ]
    realised_days = REALISED_SHARE * d1["days_gained"]
    alternatives = [
        ["Change nothing", "0", "The weekly review stays; the team hears 3.5 days later on average"],
        ["Hold more stock instead", f"{realised_days * carry_day:,.0f} a year, and CHF {realised_days * stock_day:,.0f} tied up",
         f"The same {realised_days:.2f} days of cover on every part, with certainty"],
        ["Buy a risk-monitoring platform",
         f"{PLATFORM_USD_PER_YEAR[0] * CHF_PER_USD:,.0f} to {PLATFORM_USD_PER_YEAR[1] * CHF_PER_USD:,.0f} a year and up",
         "Alerts on a mapped supply base; the briefs against Talgrat's own stock and contracts are not included"],
        ["The monitor", f"{sum(RUN_PER_YEAR.values()):,.0f} a year, {-(efficiency_per_year() - sum(RUN_PER_YEAR.values())):,.0f} net "
         "of the reading it replaces", "Warnings, the stock and money check, and a cited draft for a person to approve"],
    ]
    return {
        "one_off_chf": dict(ONE_OFF), "run_per_year_chf": dict(RUN_PER_YEAR),
        "one_off_total_chf": sum(ONE_OFF.values()), "run_total_per_year_chf": sum(RUN_PER_YEAR.values()),
        "total_cost_chf": total_cost(), "horizon_years": HORIZON_YEARS,
        "efficiency_per_year_chf": efficiency_per_year(),
        "net_run_per_year_chf": efficiency_per_year() - sum(RUN_PER_YEAR.values()),
        "cost_per_year_all_in_chf": -quiet_end / HORIZON_YEARS,
        "margin_per_day_chf": margin_day, "revenue_per_day_chf": d1["revenue_per_day_chf"],
        "days_gained_measured": d1["days_gained"], "days_gained_range": [quick[0], quick[-1]],
        "break_even_days": break_even_days(margin_day),
        "event_value_upper_chf": event_upper, "event_value_base_chf": event_base,
        "realised_share": REALISED_SHARE, "event_year": EVENT_YEAR,
        "tail_days_gained": d5_tail["days_gained"], "tail_value_margin_chf": d5_tail["value_margin_chf"],
        "tail_value_revenue_chf": d5_tail["value_revenue_chf"],
        "stock_value_per_day_chf": stock_day, "carrying_rate": CARRYING_RATE,
        "carry_per_stock_day_chf": carry_day, "stock_days_banked": STOCK_DAYS_BANKED,
        "stock_saving_per_year_chf": banked, "stock_released_chf": STOCK_DAYS_BANKED * stock_day,
        "break_even_stock_days": break_even_stock_days(carry_day),
        "cumulative_cash_chf": scenarios,
        "payback_year": {name: payback_year(cash) for name, cash in scenarios.items()},
        "max_cash_out_chf": {name: max_cash_out(cash) for name, cash in scenarios.items()},
        "break_even_interval_years": {"base": break_even_interval_years(event_base),
                                      "upper": break_even_interval_years(event_upper)},
        "replay_years": REPLAY_YEARS, "events_outlasting_stock": outlasted,
        "observed_interval_years": observed, "survey_interval_years": SURVEY_INTERVAL_YEARS,
        "chance_per_year": per_year,
        "chance_in_horizon": chance_of_event(per_year, HORIZON_YEARS), "chance_in_5_years": chance_of_event(per_year, 5),
        "expected_payout_per_year_chf": {"base": per_year * event_base, "upper": per_year * event_upper},
        "expected_net_chf": {
            "observed": {"base": expected_net(event_base, observed) if observed else None,
                         "upper": expected_net(event_upper, observed) if observed else None},
            "survey": {"base": expected_net(event_base, SURVEY_INTERVAL_YEARS),
                       "upper": expected_net(event_upper, SURVEY_INTERVAL_YEARS)}},
        "sensitivity": sensitivity, "alternatives": alternatives,
        "evidence": [list(row) for row in EVIDENCE],
        "one_off_parts": {name: [[text, v] for text, v in parts] for name, parts in ONE_OFF_PARTS.items()},
        "run_parts": {name: [text, v] for name, (text, v) in RUN_PARTS.items()},
        "stakeholders": [list(row) for row in STAKEHOLDERS],
        "assumptions": ASSUMPTIONS,
    }


def _k(x: float) -> str:
    return f"{x / 1000:,.0f}k" if abs(x) < 1e6 else f"{x / 1e6:.1f}m"


def _every(years: float) -> str:
    return "never" if math.isinf(years) else f"once every {years:.1f} years"


def _back(case: dict, key: str) -> str:
    year = case["payback_year"][key]
    return f"year {year}" if year is not None else f"not in {case['horizon_years']} years"


def render(case: dict) -> str:
    h = case["horizon_years"]
    lo, hi = case["days_gained_range"]
    cash = case["cumulative_cash_chf"]
    lines = ["# Business case for a deployment at Talgrat", "",
             f"Costs by phase against the benefits the KPIs pay for, over {h} years of running. Method and code: "
             "`eval/business_case.py`; what the days gained are worth comes from `eval/value.md`. Talgrat is "
             "invented: the francs show the order of magnitude, not a forecast.", "",
             "## In one paragraph", "",
             f"The monitor costs CHF {case['total_cost_chf']:,.0f} over {h} years and replaces CHF "
             f"{case['efficiency_per_year_chf']:,.0f} a year of news reading. If Talgrat changes nothing else and no "
             f"stop comes, it is CHF {-case['max_cash_out_chf']['no_event']:,.0f} down after {h} years: that is the "
             f"most it can lose. The monitor gave {lo} to {hi} days of earlier warning on every sudden event we "
             "replayed, and Talgrat can use those days in one of two ways, not both. **Kept as protection**, one stop "
             f"that outlasts stock, like the Renesas fire, is worth CHF {case['event_value_base_chf']:,.0f} to CHF "
             f"{case['event_value_upper_chf']:,.0f}; such a stop came once in the {case['replay_years']} years we "
             f"replayed, which is about the break-even rate. **Banked as stock**, each day of buffer stock released "
             f"saves CHF {case['carry_per_stock_day_chf']:,.0f} a year, and {case['break_even_stock_days']:.1f} days "
             f"pay for the monitor with no event at all; with {case['stock_days_banked']} days Talgrat is CHF "
             f"{cash['stock_route'][-1]:,.0f} ahead after {h} years. Both routes break even at about a day and a "
             f"half, against {lo} days or more measured.", "",
             "## Why earlier warning is worth money", ""]
    lines += [f"- **{head}.** {text} ({source})" for head, text, source in case["evidence"]]
    lines += ["", "## Assumptions", ""]
    lines += [f"- {a}" for a in case["assumptions"]]
    lines += ["", "## Costs", "", "| Item | How we get there | CHF |", "|---|---|---|"]
    for name, parts in case["one_off_parts"].items():
        lines += [f"| {name} | {'; '.join(text for text, _ in parts)} | {case['one_off_chf'][name]:,.0f} |"]
    lines += [f"| **One-off total** | | **{case['one_off_total_chf']:,.0f}** |"]
    lines += [f"| {name}, per year | {text} | {value:,.0f} |" for name, (text, value) in case["run_parts"].items()]
    lines += [f"| **Running total, per year** | | **{case['run_total_per_year_chf']:,.0f}** |",
              f"| **Total over {h} years of running** | | **{case['total_cost_chf']:,.0f}** |"]
    lines += ["", "## Benefits, mapped to the KPIs", "",
              "| KPI | What it pays for | CHF |", "|---|---|---|",
              f"| Time to alert and warning time | One day of supply gained on the sole-source chip (Renesas fire: "
              f"three products short) | {case['margin_per_day_chf']:,.0f} of gross margin a day "
              f"({case['revenue_per_day_chf']:,.0f} of revenue) |",
              f"| Time to alert, measured | {case['days_gained_measured']} days gained on the Renesas fire against the "
              f"weekly review | up to {case['event_value_upper_chf']:,.0f}; base case "
              f"{case['event_value_base_chf']:,.0f} |",
              f"| Time to alert, banked | One day less buffer stock on every purchased part, CHF "
              f"{case['stock_value_per_day_chf']:,.0f} of stock at {case['carrying_rate']:.0%} a year | "
              f"{case['carry_per_stock_day_chf']:,.0f} a year for each day |",
              f"| Warning time, measured | {case['tail_days_gained']} days gained on the rare-earth controls; worth "
              f"nothing while stock holds, the whole gap if the stop runs 120 days | up to "
              f"{case['tail_value_margin_chf']:,.0f} |",
              f"| Hours of news reading replaced | The team's manual watch | {case['efficiency_per_year_chf']:,.0f} "
              "a year |",
              "| False alarms and cost per item | They keep the running cost low: no wasted reviews, a model spend "
              "under one US cent an item | in the running costs |"]
    lines += ["", "Not counted: expediting and penalty costs avoided, the top line kept with customers who stay "
              "supplied, and a written trail of who decided what on each warning.", "",
              "## Route 1: keep the days as protection", "",
              "The savings as one line, the way a CFO reads it: "
              f"{case['days_gained_measured']} days gained x CHF {case['margin_per_day_chf']:,.0f} of gross margin a "
              f"day x {case['realised_share']:.0%} of the days turned into parts = CHF "
              f"{case['event_value_base_chf']:,.0f} for one event.", "",
              f"**Break-even in days:** the monitor pays for its {h}-year cost of CHF {case['total_cost_chf']:,.0f} "
              f"if it gains {case['break_even_days']:.1f} days of supply once, on one event that outlasts stock. In "
              f"the replay it gained {case['days_gained_measured']}.", "",
              "The value comes only from stops that outlast stock, so how often they come decides this route.", "",
              f"| How often a stop outlasts stock | Expected cash after {h} years, half the days used | All days "
              "used |", "|---|---|---|"]
    obs, sur = case["expected_net_chf"]["observed"], case["expected_net_chf"]["survey"]
    if case["observed_interval_years"]:
        lines.append(f"| Once every {case['observed_interval_years']:.0f} years (our replay: "
                     f"{case['events_outlasting_stock']} of 5 disruptions in {case['replay_years']} years) | "
                     f"{_k(obs['base'])} | {_k(obs['upper'])} |")
    lines += [f"| Once every {case['survey_interval_years']} years (McKinsey Global Institute 2020, any disruption of "
              f"a month or longer) | {_k(sur['base'])} | {_k(sur['upper'])} |",
              f"| Break-even | {_every(case['break_even_interval_years']['base'])} | "
              f"{_every(case['break_even_interval_years']['upper'])} |", "",
              f"Read as insurance: at the replay's rate the chance of such a stop is {case['chance_per_year']:.0%} a "
              f"year, {case['chance_in_horizon']:.0%} within {h} years and {case['chance_in_5_years']:.0%} within 5. "
              f"The expected payout is CHF {case['expected_payout_per_year_chf']['base']:,.0f} to "
              f"{case['expected_payout_per_year_chf']['upper']:,.0f} a year against an all-in cost of CHF "
              f"{case['cost_per_year_all_in_chf']:,.0f} a year, so on the fire alone this route about breaks even on "
              "half the days and is clearly positive on all of them. The survey rate is an upper bound for Talgrat, "
              "whose stock covers a month. The rare-earth case is on top: a 120-day stop would add up to CHF "
              f"{_k(case['tail_value_margin_chf'])} of gross margin.", "",
              "## Route 2: bank the days as less buffer stock", "",
              "Buffer stock is there to outlast the time it takes to recover, and that time starts when the company "
              f"hears of the problem. The monitor heard {lo} to {hi} days before the weekly review on every sudden "
              "event we replayed, so the same cover needs that much less stock. From the parts list and the bill of "
              f"materials, one day of stock of every purchased part is CHF {case['stock_value_per_day_chf']:,.0f}; at "
              f"a carrying cost of {case['carrying_rate']:.0%} a year, each day released saves CHF "
              f"{case['carry_per_stock_day_chf']:,.0f} a year.", "",
              f"**Break-even in days of stock:** {case['break_even_stock_days']:.1f} days released pay for the "
              f"monitor over {h} years with no event at all. Releasing {case['stock_days_banked']} days, fewer than "
              f"the smallest gain we measured, saves CHF {case['stock_saving_per_year_chf']:,.0f} a year, frees CHF "
              f"{case['stock_released_chf']:,.0f} of working capital once (not counted in the totals), and leaves "
              f"Talgrat CHF {cash['stock_route'][-1]:,.0f} ahead after {h} years.", "",
              "The price of this route: the days are spent. If a fire comes, the realised "
              f"{case['realised_share'] * case['days_gained_measured']:.2f} days roughly make up for the "
              f"{case['stock_days_banked']} days of stock released, so cover is about what it is today instead of "
              "better, and against a problem that never reaches the news cover is "
              f"{case['stock_days_banked']} days thinner. The pilot measures the days gained on live news before any "
              "stock is released.", "",
              "## Cumulative cash, CHF", "",
              "| Scenario | " + " | ".join(f"Year {y}" for y in range(h + 1)) + " | Lowest point | Pays back |",
              "|---|" + "---|" * (h + 3)]
    names = {"no_event": "Nothing else changes, no stop outlasts stock",
             "one_event_base": f"Route 1: one Renesas-type stop in year {case['event_year']}, half of the days used",
             "one_event_upper": f"Route 1: one Renesas-type stop in year {case['event_year']}, all days used",
             "stock_route": f"Route 2: {case['stock_days_banked']} days of stock released, no stop",
             "stock_route_one_event": f"Route 2: {case['stock_days_banked']} days released and one stop in year "
                                      f"{case['event_year']}, half of the days used"}
    for key, label in names.items():
        lines.append(f"| {label} | " + " | ".join(_k(v) for v in cash[key]) +
                     f" | {_k(case['max_cash_out_chf'][key])} | {_back(case, key)} |")
    lines += ["", "Year 0 is the build, the pilot and the productization. The lowest point is what the CFO has to be "
              "ready to fund before anything comes back; before the gate after the pilot it is the build and the "
              f"pilot only, CHF {sum(list(case['one_off_chf'].values())[:2]):,.0f}.", "",
              "## What else Talgrat could do", "", "| Option | Cost, CHF | What it gives |", "|---|---|---|"]
    lines += [f"| {name} | {cost} | {gives} |" for name, cost, gives in case["alternatives"]]
    lines += ["", "Platform prices are list prices found on vendor comparison sites in November 2026, converted at "
              "USD 1 = CHF 0.85; a quote would be needed.", "",
              f"## What changes the answer", "",
              f"Cash after {h} years when one assumption changes and the rest stay at the base case. Route 1 with one "
              f"stop in year {case['event_year']}; route 2 with no stop.", "",
              "| Route | Assumption | Worse | Base | Better |", "|---|---|---|---|---|"]
    for row in case["sensitivity"]:
        cells = " | ".join(f"{label}: {_k(net)}" for label, net in row["cases"])
        lines.append(f"| {'1, protection' if row['route'] == 'protection' else '2, stock'} | {row['assumption']} | {cells} |")
    lines += ["", "## Who is involved", "", "| Role | Who | What they do |", "|---|---|---|"]
    lines += [f"| {role} | {who} | {what} |" for role, who, what in case["stakeholders"]]
    lines += ["", "The decision is staged: the pilot is funded first, and the productization only if the four KPI "
              "targets are met after three months.", ""]
    return "\n".join(lines)


def main() -> int:
    value = json.loads((HERE / "results" / "value.json").read_text(encoding="utf-8"))
    case = build(value)
    (HERE / "business_case.md").write_text(render(case), encoding="utf-8")
    (HERE / "results" / "business_case.json").write_text(json.dumps(case, indent=1) + "\n", encoding="utf-8")
    print(f"total cost CHF {case['total_cost_chf']:,.0f}, break-even {case['break_even_days']:.2f} days, "
          f"measured {case['days_gained_measured']} days")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
