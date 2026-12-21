"""Home (docs/ux-plan.md section 8, Home): show first, explain on click. On load: the hero line and
one sentence, the four-step strip, four tiles, the story cards, the story picker with the brief
preview, and two collapsed strips, "About" and "How well it works". The v2 texts live inside those
strips or in hover titles; nothing is removed.

Every number is read from the committed runs, the evaluation files, the company data and the
ground truth through ui; the only arithmetic here is formatting and counting rows. The helpers
are pure so tests can call them without running the page; the page body runs only when
Streamlit executes this file (it runs pages as "__main__").
"""
from datetime import date

import streamlit as st

import render
import ui
from sdm import brief
from sdm import words as W

NUMBERS = brief.NUMBER_WORDS
LABEL_MAX_WORDS, SUB_MAX_WORDS = 3, 8

CSS = """
<style>
.sdm-home-top { display: flex; align-items: center; gap: var(--s3, 24px); flex-wrap: wrap; }
.sdm-home-top .sdm-home-hero { flex: 1 1 480px; }
.sdm-home-map { flex: none; }
.sdm-home-hero { max-width: 900px; margin: 1.0rem 0 1.1rem; color: var(--ink); }
.sdm-home-hero .lead { font-size: 2.3rem; font-weight: 750; line-height: 1.15; letter-spacing: -0.01em;
                       margin: 0 0 .7rem; }
.sdm-home-hero p { font-size: 1.08rem; line-height: 1.55; margin: .35rem 0; }
.sdm-home-flow { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 22px; margin: .2rem 0 .3rem;
                 max-width: 980px; }
.sdm-home-flow .step { position: relative; background: var(--soft); border-radius: 10px; padding: 10px 14px; }
.sdm-home-flow .step:not(:last-child)::after { content: ""; position: absolute; right: -15px; top: 50%;
    width: 8px; height: 8px; border-top: 2px solid var(--teal); border-right: 2px solid var(--teal);
    transform: translateY(-50%) rotate(45deg); }
.sdm-home-flow .what { font-weight: 650; color: var(--ink); line-height: 1.3; }
.sdm-home-flow .note { font-size: .85rem; color: var(--muted); margin-top: .2rem; line-height: 1.35; }
.sdm-home-caption { font-size: .92rem; color: var(--teal); font-weight: 600; margin: .4rem 0 1.4rem; }
.sdm-home-tiles { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin: .4rem 0 .4rem; }
.sdm-home-tiles .sdm-tile { padding: 16px 18px; border: 1px solid var(--line); cursor: help; }
.sdm-home-tiles .big { font-size: 2.4rem; }
.sdm-home-h { font-size: 1.45rem; font-weight: 700; color: var(--ink); margin: 1.6rem 0 .8rem; }
.st-key-home_cards [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) { display: grid !important;
    grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; }
.st-key-home_cards [data-testid="stColumn"] { width: auto !important; min-width: 0 !important; flex: none !important; }
.st-key-home_cards [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { height: 100%; }
.st-key-home_cards [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] { flex: 1 1 auto; }
[class*="st-key-home_card_"] { height: 100%; justify-content: space-between; padding: 16px 18px !important;
    border-radius: 12px !important; background: #fff; border-left-width: 6px !important; }
.sdm-home-card { margin-bottom: .6rem; cursor: help; }
.sdm-home-card .title { font-weight: 700; font-size: 1.08rem; line-height: 1.3; color: var(--ink); }
.sdm-home-card .meta { font-size: .86rem; color: var(--muted); margin: .3rem 0 .5rem; }
.sdm-home-card .num .v { font-size: 1.7rem; font-weight: 700; color: var(--teal); }
.sdm-home-card .num.red .v { color: var(--red); }
.sdm-home-card .num .l { font-size: .95rem; color: var(--ink); margin-left: .3rem; }
.sdm-home-card .decided { display:inline-block; font-size:.78rem; font-weight:600; padding:2px 8px; border-radius:999px;
                          background:#E8F3EF; color:#12473A; margin-bottom: .45rem; }
[class*="st-key-home_go_"] a { background: var(--teal); border-radius: 8px; padding: 6px 14px; }
[class*="st-key-home_go_"] a:hover { background: #18594A; }
[class*="st-key-home_go_"] a * { color: #fff !important; font-weight: 600; }
[class*="st-key-home_more_"] a * { color: var(--teal) !important; }
.st-key-home_pick { max-width: 640px; }
.st-key-home_brief { margin-bottom: 1.6rem; max-width: 980px; }
.st-key-home_strips { margin-top: 1.4rem; }
.sdm-home-sub { font-weight: 700; color: var(--ink); margin: 1rem 0 .3rem; }
.sdm-home-table { width: 100%; border-collapse: collapse; border: none !important; font-size: .93rem; margin: .4rem 0 .8rem; }
.sdm-home-table th, .sdm-home-table td { border-left: none !important; border-right: none !important; border-top: none !important; }
.sdm-home-table th { text-align: left; font-weight: 600; color: var(--muted); border-bottom: 1px solid var(--line);
                     padding: 6px 10px 6px 0; }
.sdm-home-table td { vertical-align: top; border-bottom: 1px solid var(--line); padding: 7px 10px 7px 0; color: var(--ink); }
.sdm-home-list { margin: .2rem 0 .8rem 1.1rem; padding: 0; line-height: 1.6; }
.sdm-home-steps { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin: .3rem 0 .4rem; }
.sdm-home-step { background: var(--soft); border-radius: 10px; padding: 14px 16px; }
.sdm-home-step .n { display:inline-block; width: 28px; height: 28px; border-radius: 50%; background: var(--teal); color:#fff;
                    text-align:center; line-height: 28px; font-weight: 700; margin-bottom: .5rem; }
.sdm-home-step .what { font-weight: 600; color: var(--ink); line-height: 1.4; }
.sdm-home-step .note { font-size: .86rem; color: var(--muted); margin-top: .4rem; line-height: 1.4; }
.sdm-home-p { line-height: 1.6; margin: .3rem 0; color: var(--ink); }
@media (max-width: 1279px) {
  .st-key-home_cards [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 900px) {
  .sdm-home-tiles, .sdm-home-steps, .sdm-home-flow { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .sdm-home-flow .step::after { display: none; }
}
@media (max-width: 640px) {
  .st-key-home_cards [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]), .sdm-home-tiles, .sdm-home-steps,
  .sdm-home-flow { grid-template-columns: 1fr; }
}
</style>
"""

# The hand-written texts of the plan (section 8 Home, and section 3 Home for what moves into the strips).
HEADLINE = "An early-warning system for a factory's suppliers."
CAPTION = "Today six people do this by reading the news by hand."
SHOCK_KINDS = "a factory fire, a winter storm, a blocked canal, attacks on ships, an export ban"
SHOCK_KINDS_SHORT = "fire, storm, canal, ship attacks, export ban"
LOOKALIKE_SUB = "news about a similar name or event, such as Renault or Samsung Electronics"
REAL = [
    "Talgrat Drive Systems is invented, and so are its stock, sales figures, contracts and playbooks.",
    "Its suppliers and every news story are real, each with the date, outlet and link of the original report.",
    "The AI's answers were recorded on 27 Oct 2026, so this app replays them and runs without an account.",
    "The answer key the results are scored against was written and double-checked by AI models, "
    "not yet by people.",
]
HOW_WELL_LINES = [
    "The measures and the answer key were fixed on 27 Oct 2026, before the first scored run.",
    "The system was tuned on {dev} of the five shocks.",
    "The other {test} ran once, unseen.",
]
RED_SEA_NOTE = ("The Red Sea count starts the day after Maersk paused its ships, because the story of that day "
                "is a worked example in the prompt.")
NO_WARNING = "This story has no warning yet."


# Pure helpers

def pick_story(requested: str | None, ids: list[str], default: str = "D1") -> str:
    """The story shown on Home: the one in the URL when it exists, else Renesas, else the first."""
    if requested in ids:
        return requested
    return default if default in ids else ids[0]


def robustness_lines(r: dict) -> list[str]:
    """One sentence per robustness check whose result file exists (docs/robustness-plan.md section 4)."""
    lines = []
    if b := r.get("blind"):
        found = (f", {b['found']} of {b['threads']} port disruptions noticed" if b.get("found") is not None else "")
        lines.append(f"On {b['items']} fresh news stories from autumn 2025, never seen before: {b['warnings']} "
                     f"warnings, {b['false_alarms']} false alarms{found}.")
    if p := r.get("paraphrase"):
        lines.append(f"Rewritten in new words, {p['same']} of {p['items']} stories got the same decision.")
    if v := r.get("live"):
        lines.append(f"Run live on {v['items']} real news stories from November 2026: {v['found']} of {v['relevant']} "
                     f"that matter to us recognised, {v['warnings']} warnings, {v['false_alarms']} false alarms.")
    return lines


def number_word(n: int) -> str:
    return NUMBERS.get(n, str(n))


def intro(n_read: int) -> str:
    """The one sentence under the headline (section 8, Home 1), with the count of news stories read."""
    return (f"Talgrat Drive Systems is a made-up Swiss maker of e-bike motors. This monitor read {n_read} real news "
            "stories, flagged the ones that threaten a part Talgrat buys, worked out the money at stake, and drafted "
            "what to do. A person approves every draft.")


def flow(first_year: int, last_year: int) -> list[dict]:
    """The four-step strip: a short label and one sub-line each; the v2 step text is the hover."""
    full = steps(brief.STEP_LIMITS["exposure"])
    rows = [("Reads the news", f"real stories, {first_year} to {last_year}"),
            ("Finds what it hits", "our suppliers, parts, routes"),
            ("Stock against stop", "how long stock lasts, sales at stake"),
            ("A person approves", "nothing is sent or ordered")]
    return [{"label": label, "sub": sub, "hover": f"{what} ({note})"}
            for (label, sub), (what, note) in zip(rows, full, strict=True)]


def hero(n_read: int, first_year: int, last_year: int) -> list[str]:
    """The four v2 hero sentences, kept for the About strip."""
    return [
        HEADLINE,
        "Talgrat Drive Systems is a made-up Swiss company that builds e-bike motors from parts bought in Japan, "
        "the US, China and Europe. Its suppliers, and every news story here, are real. When a supplier's factory "
        "burns, a canal blocks or a country stops exports, Talgrat can run out of parts within weeks.",
        f"This monitor read {n_read} real news stories from {first_year} to {last_year}, flagged the ones that "
        "threaten a part Talgrat buys, worked out how long the stock lasts and how much money is at stake, and "
        "drafted what the team should do. A person approves every draft; the system never orders or sends anything.",
        "Today that work is done by six people reading the news by hand.",
    ]


def read_span(rows: list[dict]) -> tuple[int, int, int]:
    """Number of news stories read in the runs and the first and last year among them."""
    years = [int(r["date"][:4]) for r in rows]
    return len(rows), min(years), max(years)


def tiles(t: dict, truth: list[dict], n_read: int) -> list[dict]:
    """The four tiles: big number, a label of at most three words, a sub-line of at most eight, and
    the v2 sentence as the hover. Every number comes from t (ui.tiles())."""
    starts = sorted(g["start"] for g in truth)
    span = f"{starts[0][:4]} to {starts[-1][:4]}"
    impact = W.STORIES["D5"]["impact_phrase"]
    return [
        {"big": str(t["shocks"]), "label": "real supply shocks", "sub": SHOCK_KINDS_SHORT,
         "hover": f"{t['shocks']} real supply shocks, {span}: {SHOCK_KINDS}."},
        {"big": str(t["warnings"]), "label": "warnings raised", "sub": f"out of {n_read} news stories read",
         "hover": f"{t['warnings']} warnings raised out of {n_read} real news stories read."},
        {"big": str(t["false_alarms"]), "label": "false alarms", "sub": f"on {t['distractors']} look-alike stories",
         "hover": f"{t['false_alarms']} false alarms on {t['distractors']} look-alike stories: {LOOKALIKE_SUB}."},
        {"big": str(t["warning_days_d5"]), "label": "days of warning", "sub": "when China limited magnet exports",
         "hover": f"{t['warning_days_d5']} days of warning when China limited magnet exports, before {impact}."},
    ]


def value_line(t: dict) -> str:
    return (f"Across the {number_word(t['shocks'])} shocks, the days of warning were worth up to "
            f"{brief.money(t['value_revenue_chf'])} in sales, against {brief.money(t['value_cost_chf'])} for all "
            "the warnings' AI calls and reading time.")


def decision_badge(decision) -> str:
    """Badge text for a story whose key warning has a decision; '' when there is none."""
    if decision is None:
        return ""
    when = brief.date_words(date.fromisoformat(decision.decided_at[:10]))
    verb = {"approve": "Approved", "edit": "Approved with edits", "reject": "Rejected"}[decision.action]
    return f"{verb} by {decision.reviewer} on {when}"


def key_decision(s: dict, decisions: dict):
    """The latest decision on the story's key warning, or None."""
    key = s["card"].get("key_alert")
    alert = next((a for a in s["alerts"] if a["alert_id"] == key), None)
    return decisions.get((alert["alert_id"], alert["item_id"])) if alert else None


def card_view(card: dict) -> dict:
    """What a story card shows: the stripe colour of the peak severity, the title, one line
    '{who} · {dates}', one big number with its label. The flagged line, the outcome sentence and the
    status go into the hover. A card without a peak severity or a number gets no stripe or number."""
    severity = card.get("peak_severity")
    number = card.get("number") or {}
    hover = [f"{capital(x)}." for x in (card.get("flagged"), card.get("outcome")) if x]
    if severity in W.SEVERITY:
        hover.insert(0, f"Worst warning: {W.SEVERITY[severity]}.")
    if card.get("status"):
        hover.append(f"Status: {card['status'].lower()}.")
    return {"stripe": W.SEVERITY_COLOUR.get(severity, ""), "title": card["title"],
            "meta": " · ".join(x for x in (card.get("who"), card.get("dates")) if x),
            "value": number.get("value", ""), "label": number.get("label", ""),
            "red": number.get("label") == "at risk", "hover": " ".join(hover)}


def stripe_css(story_id: str, colour: str) -> str:
    """The left stripe of one story card; '' when there is no colour or the story id is not a plain word."""
    if not colour or not story_id.replace("_", "").isalnum():
        return ""
    return f"<style>.st-key-home_card_{story_id} {{ border-left-color: {colour} !important; }}</style>"


def _place(company, site_id: str) -> str:
    name = W.SITES[site_id]
    country = W.COUNTRIES.get(company.sites[site_id].country, "")
    bare = country.removeprefix("the ")
    return name if not bare or bare in name else f"{name}, {bare}"


def _plant(plant: str) -> str:
    city, _, code = plant.rpartition(" ")
    return f"{city}, {W.COUNTRIES[code].removeprefix('the ')}" if code in W.COUNTRIES else plant


def company_minute(company) -> dict:
    """Talgrat in one minute: products with yearly sales, what it buys from whom, the sea routes, counts."""
    products = [f"{capital(W.PRODUCTS[p.product_id])}: {brief.money(p.annual_revenue_chf)} a year, made in {_plant(p.plant)}"
                for p in company.products.values()]
    parts = []
    for p in company.parts.values():
        source = f"{W.SUPPLIERS[p.primary_supplier_id]}, {_place(company, p.primary_site_id)}"
        if p.sole_source or not p.alt_supplier_id:
            backup = "None: our only supplier"
        else:
            backup = (f"{W.SUPPLIERS[p.alt_supplier_id]}, {_place(company, p.alt_site_id)}; its parts can be used "
                      f"after {p.alt_qualification_weeks} weeks")
        parts.append({"part": capital(W.PARTS[p.part_id]), "from": source, "second": backup})
    routes = []
    for lane in company.lanes.values():
        if lane.mode != "sea":
            continue
        carried = list(dict.fromkeys(W.PARTS[p.part_id] for p in company.parts.values()
                                     if p.inbound_lane_id == lane.lane_id))
        through = brief.join_words([f"the {r}" for r in lane.route])
        cape = (f", or {lane.transit_days_via_cape} days around the Cape of Good Hope"
                if lane.transit_days_via_cape else "")
        ships = brief.join_words([W.SUPPLIERS[c] for c in lane.carriers])
        routes.append(f"{capital(W.LANES[lane.lane_id])}: {lane.transit_days} days "
                      f"through {through}{cape}, with {ships}. It carries the {brief.join_words(carried)}.")
    makers = [s for s in company.suppliers if s not in W.CARRIERS]
    carriers = [s for s in company.suppliers if s in W.CARRIERS]
    counts = f"{len(makers)} suppliers, {len(company.sites)} factories, {len(carriers)} logistics providers"
    return {"products": products, "parts": parts, "routes": routes, "counts": counts}


def steps(lookups: int) -> list[tuple[str, str]]:
    """How it works: the four numbered steps with their bracketed notes."""
    return [
        ("Reads each news story and asks: is this about a part we buy, how serious is it?", "AI, fixed answer form"),
        ("Works out how long our stock lasts and how much in sales is at stake",
         "plain arithmetic from our stock and sales figures; the AI only chooses which figures to look up, inside a "
         f"budget of {lookups} lookups"),
        ("Drafts what to do, quoting our contracts and emergency playbooks", "AI, allowed to use only the quoted clauses"),
        ("A person reads, edits and approves", "people"),
    ]


def capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def one_decimal(x: float) -> str:
    return "0" if x == 0 else f"{x:.1f}"


def timing(story_id: str, d: dict) -> str:
    """The first warning of one shock in words, from the evaluation's time to alert or warning time."""
    anchor = W.STORIES[story_id]["anchor"]
    if "time_to_alert_days" in d:
        n = d["time_to_alert_days"]
        return f"the same day {anchor}" if n == 0 else f"{brief.days(n)} after {anchor}"
    n = d["warning_time_days"]
    if n == 0:
        return f"the same day {anchor}"
    return f"{brief.days(n)} before {anchor}" if n > 0 else f"{brief.days(-n)} after {anchor}"


def how_well_rows(hw: dict) -> list[tuple[str, str, str]]:
    """Rows of the dev vs unseen-test table: label, tuned-on value, unseen value."""
    def first(split: str) -> str:
        order = [s for s in W.STORY_ORDER if s in hw[split]["disruptions"]]
        return "<br>".join(ui.esc(capital(timing(s, hw[split]["disruptions"][s]))) for s in order)

    def cited(split: str) -> str:
        c = hw[split]["citations"]
        return f"{c['citations_resolved']} of {c['citations']}"

    return [
        ("Picks out the news that matters (F1 score, 1.00 is perfect)",
         f"{hw['dev']['f1']:.2f}", f"{hw['test']['f1']:.2f}"),
        ("False alarms per 100 look-alike stories",
         one_decimal(hw["dev"]["fa_per_100"]), one_decimal(hw["test"]["fa_per_100"])),
        ("First warning", first("dev"), first("test")),
        ("Citations that point at a clause that exists", cited("dev"), cited("test")),
        ("Cost of the AI calls per news story", brief.usd(hw["dev"]["usd_per_item"]),
         brief.usd(hw["test"]["usd_per_item"])),
    ]


def prompt_line(hw: dict) -> str:
    return (f"A one-line prompt instead of the tuned one, on unseen news: {one_decimal(hw['test']['minimal_fa_per_100'])}"
            f" false alarms per 100 look-alikes, against {one_decimal(hw['test']['fa_per_100'])} with the tuned prompt.")


# Rendering

def _table(head: list[str], rows: list[list[str]]) -> str:
    th = "".join(f"<th>{h}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="sdm-home-table"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


def _read_span() -> tuple[int, int, int]:
    read = [r for run in dict.fromkeys(W.STORIES[s]["run"] for s in W.STORY_ORDER) for r in ui.items(run)]
    return read_span(read)


def supply_map_svg() -> str:
    """The Home illustration (docs/ux-plan.md section 9, item 6): the supply map in three strokes, a factory in
    Asia, the sea route, the factory in Switzerland under a ridge of mountains. Teal lines on the soft background,
    no text; decorative, so aria-hidden."""
    line = 'fill="none" stroke="#1F6F5C" stroke-linecap="round" stroke-linejoin="round"'
    return ('<svg class="sdm-home-map" xmlns="http://www.w3.org/2000/svg" width="320" height="150" viewBox="0 0 320 150" '
            'aria-hidden="true" focusable="false">'
            '<rect x="0" y="0" width="320" height="150" rx="12" fill="#F3F6F9"/>'
            f'<path d="M24 112V82l14 9V82l14 9V82l14 9v21Z M58 82V66h6v20" {line} stroke-width="2"/>'
            f'<path d="M82 104C130 70 190 70 238 104" {line} stroke-width="2" stroke-dasharray="2 7"/>'
            f'<path d="M96 122c8-4 12-4 20 0s12 4 20 0 12-4 20 0 12 4 20 0 12-4 20 0" {line} stroke-width="1.5"/>'
            f'<path d="M248 112V88h40v24Z M254 88l10-9 10 9 M258 112v-10h12v10 M226 70l18-22 12 13 10-12 22 21" {line} '
            'stroke-width="2"/>'
            '</svg>')


def _hero(n_read: int, first_year: int, last_year: int) -> None:
    cells = "".join(f'<div class="step" title="{ui.esc(x["hover"])}"><div class="what">{ui.esc(x["label"])}</div>'
                    f'<div class="note">{ui.esc(x["sub"])}</div></div>' for x in flow(first_year, last_year))
    ui.html_block(f'<div class="sdm-home-top"><div class="sdm-home-hero"><div class="lead">{ui.esc(HEADLINE)}</div>'
                  f'<p>{ui.esc(intro(n_read))}</p></div>{supply_map_svg()}</div>'
                  f'<div class="sdm-home-flow">{cells}</div><div class="sdm-home-caption">{ui.esc(CAPTION)}</div>')


def _tiles(stories: list[dict], n_read: int) -> None:
    truth = [s["truth"] for s in stories if s["story"] in W.STORIES]
    cells = "".join(f'<div class="sdm-tile" title="{ui.esc(x["hover"])}"><div class="big">{ui.esc(x["big"])}</div>'
                    f'<div class="label">{ui.esc(x["label"])}</div><div class="sub">{ui.esc(x["sub"])}</div></div>'
                    for x in tiles(ui.tiles(), truth, n_read))
    ui.html_block(f'<div class="sdm-home-tiles">{cells}</div>')


def _card(s: dict) -> None:
    c = s["card"]
    v = card_view(c)
    badge = decision_badge(key_decision(s, ui.decisions(s["run"])))
    parts = [f'<div class="decided">{ui.esc(badge)}</div>' if badge else "",
             f'<div class="title">{render.mark(render.story_kind(s))}{ui.esc(v["title"])}</div>',
             f'<div class="meta">{ui.esc(v["meta"])}</div>' if v["meta"] else "",
             f'<div class="{"num red" if v["red"] else "num"}"><span class="v">{ui.esc(v["value"])}</span> <span class="l">{ui.esc(v["label"])}</span></div>'
             if v["value"] else ""]
    with st.container(border=True, key=f"home_card_{s['story']}"):
        ui.html_block(stripe_css(s["story"], v["stripe"])
                      + f'<div class="sdm-home-card" title="{ui.esc(v["hover"])}">{"".join(parts)}</div>')
        with st.container(horizontal=True, gap="small", vertical_alignment="center"):
            if c.get("key_alert"):
                with st.container(key=f"home_go_{s['story']}", width="content"):
                    st.page_link(ui.PAGES["brief"], label="What we should do",
                                 query_params={"story": s["story"], "alert": c["key_alert"]})
            with st.container(key=f"home_more_{s['story']}", width="content"):
                st.page_link(ui.PAGES["story"], label="How it unfolded", query_params={"story": s["story"]})


def _cards(stories: list[dict]) -> None:
    ui.html_block(f'<div class="sdm-home-h">The {number_word(len(stories))} stories</div>')
    with st.container(key="home_cards"):
        for col, s in zip(st.columns(len(stories)), stories):
            with col:
                _card(s)


def _write_story() -> None:
    st.query_params["story"] = st.session_state["home_story"]


def _preview(stories: list[dict]) -> str:
    import preview

    ids = [s["story"] for s in stories]
    titles = {s["story"]: s["card"]["title"] for s in stories}
    selected = pick_story(st.query_params.get("story"), ids)
    ui.html_block('<div class="sdm-home-h">A draft brief</div>')
    with st.container(key="home_pick"):
        # The URL is the source of truth: the widget starts from ?story= and writes it back on change.
        st.session_state["home_story"] = selected
        st.selectbox("Story", ids, key="home_story", format_func=lambda i: titles[i], on_change=_write_story,
                     label_visibility="collapsed")
    s = ui.story(selected)
    alert = ui.alert_of(s, s["card"].get("key_alert")) if s else None
    with st.container(key="home_brief"):
        if alert:
            preview.render_preview(s, alert, key="home")
        else:
            st.markdown(NO_WARNING)
    return selected


def _about(n_read: int, first_year: int, last_year: int) -> None:
    c = company_minute(ui.company())
    sub = '<div class="sdm-home-sub">{}</div>'.format
    ui.html_block("".join(f'<p class="sdm-home-p">{ui.esc(p)}</p>' for p in hero(n_read, first_year, last_year)[1:]))
    ui.html_block(sub("Talgrat in one minute")
                  + f'<p class="sdm-home-p"><b>{ui.esc(c["counts"])}.</b> {capital(number_word(len(c["products"])))} products:</p>'
                  '<ul class="sdm-home-list">' + "".join(f"<li>{ui.esc(p)}</li>" for p in c["products"]) + "</ul>")
    ui.html_block(_table(["What we buy", "From", "Second supplier"],
                         [[ui.esc(p["part"]), ui.esc(p["from"]), ui.esc(p["second"])] for p in c["parts"]]))
    ui.html_block(f'<p class="sdm-home-p">{capital(number_word(len(c["routes"])))} sea routes:</p><ul class="sdm-home-list">'
                  + "".join(f"<li>{ui.esc(r)}</li>" for r in c["routes"]) + "</ul>")
    cells = "".join(f'<div class="sdm-home-step"><div class="n">{n}</div><div class="what">{ui.esc(what)}</div>'
                    f'<div class="note">[{ui.esc(note)}]</div></div>'
                    for n, (what, note) in enumerate(steps(brief.STEP_LIMITS["exposure"]), 1))
    ui.html_block(sub("How it works") + f'<div class="sdm-home-steps">{cells}</div>')
    ui.html_block(sub("What is real and what is not") + "".join(f'<p class="sdm-home-p">{ui.esc(x)}</p>' for x in REAL))


def _how_well() -> None:
    hw = ui.how_well()
    n_dev, n_test = len(hw["dev"]["disruptions"]), len(hw["test"]["disruptions"])
    lines = [value_line(ui.tiles())] + [line.format(dev=number_word(n_dev), test=number_word(n_test))
                                        for line in HOW_WELL_LINES] + robustness_lines(ui.robustness())
    ui.html_block("".join(f'<p class="sdm-home-p">{ui.esc(x)}</p>' for x in lines))
    head = ["", f"Tuned on ({number_word(n_dev)} shocks)", f"Unseen ({number_word(n_test)} shocks)"]
    ui.html_block(_table(head, [[ui.esc(a), b, c_] for a, b, c_ in how_well_rows(hw)]))
    ui.html_block(f'<p class="sdm-home-p"><b>{ui.esc(prompt_line(hw))}</b></p>'
                  f'<p class="sdm-home-p sdm-small">{ui.esc(RED_SEA_NOTE)}</p>')


def _strips(n_read: int, first_year: int, last_year: int) -> None:
    with st.container(key="home_strips"):
        with st.expander("About"):
            _about(n_read, first_year, last_year)
        with st.expander("How well it works"):
            _how_well()


def main() -> None:
    ui.html_block(CSS)
    stories = ui.stories()
    span = _read_span()
    _hero(*span)
    _tiles(stories, span[0])
    # Home is about the five replayed shocks. Live items can be many; they sit on "Run it on new news".
    five = [s for s in stories if s["story"] in W.STORIES]
    _cards(five)
    selected = _preview(five)
    _strips(*span)
    ui.marker("home", story=selected)


if __name__ == "__main__":
    main()
