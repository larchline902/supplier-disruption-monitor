"""The brief renderer (docs/ux-plan.md sections 3 and 8, Brief), used by the Brief page.

v3 rule: show first, explain on click. render_brief draws, in order: the short headline with the
severity word and date, the real news line, the row of big numbers (app/preview.py), what we buy as
compact rows, the stock bars with "How the numbers add up" folded, the options as cards with
"See the clause" folded, the first open question with the rest folded, the compact decision form,
and the collapsed "Why it thinks so" and "Trace". Nothing is dropped from v2: every sentence sits one
click deeper. Every number is read from the committed run, the company data and the evaluation
files; nothing here calls a model.

The pure helpers above render_brief (step names, the edit text, the banner and flash sentences, the
evaluation lines, the short lines of the v3 layout) take plain data, so tests can call them without
Streamlit running.
"""
import json
import re
from datetime import date, datetime, timedelta

import streamlit as st

import preview
import ui
from sdm import brief, inbox
from sdm import words as W

PURCHASING = "Purchasing"
DRAFTS = "It drafts, a person approves: nothing is sent or ordered by this system."
NO_NAME = "Add your name first"
NO_OPTION = "Tick at least one option first, or reject the draft."
NO_OPTIONS = "The draft proposes no option; a person should decide."
NO_GAPS = "Nothing else the documents leave open."
WHY_CAPTION = ("First read by the AI before the stock and money were worked out; the numbers above come from "
               "the code.")
MCP_LINE = ("Tools ran in-process; the same tools run as an MCP server, and the dev run over MCP gave identical "
            "warnings apart from token counts (eval/mcp.md).")
# Section labels of the v3 brief: at most three words each.
H_WHAT = "What happened"
H_BUY = "What we buy"
H_STOCK = "Stock against stop"
H_STOCK_LANE = "Stock against delay"
H_ADD_UP = "How the numbers add up"
H_TODO = "What to do"
H_OPEN = "Open questions"
H_DECISION = "Decision"
# The three model steps of a warning: plain step name and the answer form the code checks.
STEPS = {"triage": ("first read", "Triage"), "exposure": ("lookups", "ExposureRequest"),
         "note": ("draft", "MitigationNote")}
# Words the surface avoids (docs/ux-plan.md section 3) and field names such as outage_days.
AVOID = re.compile(r"\b(fabs?|sites?|alerts?|outages?|triage|exposure|cover|lanes?)\b|\w_\w", re.IGNORECASE)
LOW_CONFIDENCE = "#B7791F"

CSS = """
<style>
div[class*="st-key-sdmbrief_"] { max-width: 960px; }
.sdm-b-h { font-size: 1.12rem; font-weight: 700; color: var(--ink); margin: 1.1rem 0 .35rem; }
.sdm-b-headline { font-size: 1.55rem; font-weight: 700; line-height: 1.3; color: var(--ink); margin-top: .4rem; }
.sdm-b-headline.inline { font-size: 1.25rem; }
.sdm-b-meta { margin: .45rem 0 .1rem; font-size: .9rem; color: var(--muted); }
.sdm-b-news { font-size: .92rem; color: var(--muted); margin-top: .2rem; }
.sdm-b-news a { color: var(--ink); }
.sdm-b-p { font-size: .98rem; line-height: 1.55; color: var(--ink); margin: .25rem 0 .5rem; }
.sdm-b-list { margin: .2rem 0 .6rem 1.1rem; padding: 0; font-size: .96rem; line-height: 1.5; color: var(--ink); }
.sdm-b-list li { margin: .2rem 0; }
.sdm-b-buy { display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1.3fr) minmax(0, 1fr) minmax(0, 1fr);
             gap: 2px 14px; font-size: .95rem; color: var(--ink); margin: .2rem 0 .4rem; }
.sdm-b-buy div { padding: 3px 0; border-bottom: 1px solid var(--line); overflow-wrap: anywhere; }
.sdm-b-buy .part { font-weight: 600; }
.sdm-b-buy .only { color: var(--red); }
.sdm-b-bars { max-width: 860px; margin: .3rem 0 .2rem; overflow-x: auto; }
.sdm-b-total { font-size: 1.02rem; font-weight: 700; color: var(--ink); margin: .5rem 0 .2rem; }
div[class*="st-key-sdmopt_"] { background: #fff; }
.sdm-b-opt .t { font-weight: 700; font-size: 1.05rem; color: var(--ink); }
.sdm-b-opt .n { display: inline-block; min-width: 1.6rem; color: var(--teal); }
.sdm-b-opt .act { font-size: .96rem; line-height: 1.5; color: var(--ink); margin: .25rem 0 .2rem; }
.sdm-b-opt .rests { font-size: .84rem; color: var(--muted); margin-top: .2rem; }
.sdm-b-lab { font-size: .88rem; font-weight: 600; color: var(--ink); margin-top: .35rem; }
.sdm-b-quote { border-left: 3px solid #9CCBBF; background: var(--soft); border-radius: 0 8px 8px 0;
               padding: 6px 12px; font-size: .9rem; line-height: 1.45; color: var(--ink); margin: .2rem 0 .3rem;
               font-style: italic; }
.sdm-b-gap { background: var(--amber-bg); border-radius: 8px; padding: 6px 12px; color: #5C3D0A; font-size: .9rem;
             margin: .35rem 0 .1rem; }
.sdm-b-drafts { font-weight: 600; color: var(--teal); margin: .2rem 0 .5rem; }
.sdm-b-banner { background: #E8F3EF; border-radius: 8px; padding: 10px 14px; color: #12473A; margin: .3rem 0 .6rem; }
.sdm-b-banner.reject { background: #F6E3DF; color: #6B2216; }
.sdm-b-flash { background: #EAF1FB; border-radius: 8px; padding: 10px 14px; color: #1E3F66; margin: .3rem 0 .6rem; }
.sdm-b-error { color: var(--red); font-weight: 600; font-size: .92rem; margin: .2rem 0; }
.sdm-b-edited { white-space: pre-wrap; font-size: .9rem; line-height: 1.45; background: #fff; border-radius: 6px;
                padding: 8px 12px; margin-top: .45rem; }
.sdm-b-small { font-size: .85rem; color: var(--muted); margin: .2rem 0; }
div[class*="st-key-sdmbrief_"] [data-testid="stCode"] pre, div[class*="st-key-sdmbrief_"] [data-testid="stCode"] code { font-size: .78rem !important; }
.sdm-b-table { border-collapse: collapse; font-size: .85rem; margin: .3rem 0 .6rem; width: 100%; }
.sdm-b-table th, .sdm-b-table td { border-bottom: 1px solid var(--line); padding: 4px 8px; text-align: left;
                                   vertical-align: top; }
.sdm-b-table th { color: var(--muted); font-weight: 600; }
.sdm-b-tick { color: var(--teal); font-weight: 700; }
.sdm-b-tag { display: inline-block; font-size: .75rem; padding: 1px 7px; border-radius: 999px; background: var(--amber-bg);
             color: #5C3D0A; margin-left: 6px; }
</style>
"""


# Pure helpers

def step_rows(alert: dict) -> list[dict]:
    """One row per model call: plain step name, answer form, requests against the step's limit,
    tokens and latency. The first call is the first read. A successfully drafted note accounts
    for the last call, even when the same model was used for every step."""
    rows = []
    calls = alert.get("model_calls") or []
    note = alert.get("note") or {}
    for i, call in enumerate(calls):
        step = "triage"
        if i > 0:
            step = "note" if i == len(calls) - 1 and note and not note.get("error") else "exposure"
        name, form = STEPS[step]
        usage = call.get("usage") or {}
        rows.append({"step": name, "form": form, "model": call["model"].split(":")[-1],
                     "requests": f"requests {usage.get('requests', 0)} of {brief.STEP_LIMITS[step]}",
                     "tokens": f"{usage.get('input_tokens', 0):,} in, {usage.get('output_tokens', 0):,} out",
                     "latency": f"{call.get('latency_ms', 0) / 1000:.1f} s"})
    return rows


SELF_NAMED = re.compile(r"\b(SS\d{2}|S\d{2}|PT\d{2}|P[1-5]|L[1-5]) (?=([\w-]+))")
NAMED_CODE = re.compile(r" \((SS\d{2}|S\d{2}|PT\d{2}|P[1-5]|L[1-5])\)")


def _name(code: str) -> str:
    return (W.SUPPLIERS.get(code) or W.SITES.get(code) or W.PARTS.get(code) or W.PRODUCTS.get(code)
            or W.LANES.get(code) or "").lower()


def reason_text(text: str, company, sources: list[dict] | None = None) -> str:
    """Model text with codes replaced by names. A code followed by its own name ('S01 Renesas
    Electronics', 'SS01 Naka Factory', 'P1 TD-M90') or following it in brackets ('Naka Factory (SS01)')
    is dropped instead, so the name is not doubled."""
    def drop(m) -> str:
        name, word = _name(m.group(1)), m.group(2).lower()
        own = bool(name) and (name.split()[0] == word or f"({word})" in name)
        return "" if own else m.group(0)

    def bracket(m) -> str:
        name = _name(m.group(1))
        before = m.string[max(0, m.start() - 40):m.start()].lower()
        return "" if name and name.split()[0] in before else m.group(0)

    text = NAMED_CODE.sub(bracket, text or "")
    return brief.plain_text(SELF_NAMED.sub(drop, text), company, sources)


def due_default(warning_date: str) -> date:
    """The default due date: two days after the warning."""
    return date.fromisoformat(warning_date) + timedelta(days=2)


def option_words(numbers: list[int]) -> str:
    """'option 1', 'options 1 and 2', 'options 1, 2 and 3'."""
    if not numbers:
        return "no option"
    word = "option" if len(numbers) == 1 else "options"
    return f"{word} {brief.join_words([str(n) for n in numbers])}"


def short_date(stamp: str) -> str:
    """'9 Dec' from an ISO date or timestamp."""
    d = datetime.fromisoformat(stamp).date() if "T" in stamp else date.fromisoformat(stamp)
    return f"{d.day} {d.strftime('%b')}"


def banner_text(decision) -> str:
    """'Approved by Tomas on 9 Dec: options 1 and 2, owner Purchasing, due 1 Apr 2021.'"""
    verb = {"approve": "Approved", "edit": "Edited and approved", "reject": "Rejected"}[decision.action]
    text = f"{verb} by {decision.reviewer} on {short_date(decision.decided_at)}"
    if decision.action != "reject" and decision.options:
        text += f": {option_words(decision.options)}"
        if decision.owner:
            text += f", owner {decision.owner}"
        if decision.due:
            text += f", due {brief.date_words(decision.due)}"
    text += "."
    if decision.comment.strip():
        text += f' Comment: "{decision.comment.strip()}"'
    return text


def flash_text(name: str, when: date, supplier: str) -> str:
    return f"Recorded for {name} on {brief.date_words(when)}. Nothing was sent to {supplier} or anyone else."


def supplier_words(alert: dict, company) -> str:
    """The suppliers or carriers a warning names, for 'Nothing was sent to ...'."""
    ids = alert["linked_ids"]
    sids = list(ids["supplier_ids"]) or list(dict.fromkeys(company.sites[s].supplier_id for s in ids["site_ids"]
                                                         if s in company.sites))
    return brief.join_words([brief.supplier_name(s) for s in sids]) or "any supplier"


def note_plain(view: dict, alert: dict, company) -> str:
    """The draft as plain text for an edit: the note's summary, the numbered options with the
    clauses they rest on, and the gaps; codes replaced by names."""
    note = alert.get("note") or {}
    sources = alert.get("sources") or []
    lines = [reason_text(note.get("summary", ""), company, sources), ""]
    for o in view["options"]:
        lines.append(f"{o['n']}. {o['label']}: {o['action']}")
        if o["rests_on"]:
            lines.append("   Rests on: " + "; ".join(r["label"] for r in o["rests_on"]))
    gaps = [g for o in view["options"] for g in o["gaps"]] + brief.options_view(alert, company)[1]
    if gaps:
        lines += ["", "What the documents do not say:"] + [f"- {g}" for g in gaps]
    return "\n".join(lines).strip()


def merge_choices(choices: list[dict]) -> tuple[list[int], str | None, str | None]:
    """The ticked options, their owner(s) and the earliest due date, as one decision records them."""
    ticked = [c for c in choices if c["do"]]
    owners = list(dict.fromkeys((c["owner"] or "").strip() or PURCHASING for c in ticked))
    due = min((c["due"] for c in ticked), default=None)
    return [c["n"] for c in ticked], (brief.join_words(owners) or None), (due.isoformat() if due else None)


def eval_lines(dev: dict, test: dict) -> dict:
    """The two evaluation sentences of the collapsed sections, read from dev_v2.json and test_final.json."""
    cit = dev["full"]["citations"]
    trips = dev["full"]["budget_trips"] + test["full"]["budget_trips"]
    failures = len(dev["full"]["metrics"]["flagged"]) + len(test["full"]["metrics"]["flagged"])
    return {"citations": (f"Every citation points at a clause that exists; checked by code, "
                          f"{cit['citations_resolved']} of {cit['citations']} on dev."),
            "footer": f"{trips} budget trips and {failures} answer-form failures on dev and test."}


@st.cache_data(show_spinner=False)
def _eval() -> dict:
    read = lambda name: json.loads((inbox.RESULTS_DIR / name).read_text(encoding="utf-8"))  # noqa: E731
    return eval_lines(read("dev_v2.json"), read("test_final.json"))


# v3: the short lines of the page (docs/ux-plan.md section 8, Brief)

def news_tail(news: dict, warning_date: str) -> str:
    """The outlet after the real headline, with the news date only when it differs from the
    warning's date (the date already sits next to the severity word)."""
    outlet, when = news.get("outlet") or "the news", news.get("date") or ""
    return outlet if when in ("", warning_date) else f"{outlet}, {when}"


def rests_line(names: list[str]) -> str:
    """'rests on: ...' with clauses of one document merged: 'Our playbook for a fire or accident at a
    supplier, clauses 3 and 1; Our contract with Renesas, clause 1'. Empty when nothing is cited."""
    docs: dict[str, list[str]] = {}
    for name in names:
        doc, sep, n = name.rpartition(", clause ")
        if sep:
            docs.setdefault(doc, []).append(n)
        else:
            docs.setdefault(name, [])
    parts = [doc if not ns else f"{doc}, {'clause' if len(ns) == 1 else 'clauses'} {brief.join_words(ns)}"
             for doc, ns in docs.items()]
    return f"rests on: {'; '.join(parts)}" if parts else ""


def clause_label(card: dict) -> str:
    """The label of the expander under an option card."""
    n = len(card.get("rests_on") or [])
    return "See the clause" if n == 1 else "See the clauses" if n > 1 else "Full text"


def option_more_gaps(card: dict) -> list[str]:
    """The option's gaps that its one amber line does not show in full; they go under 'See the clause'."""
    gaps = card.get("gaps") or []
    if not gaps:
        return []
    return gaps if card.get("gap_line") != gaps[0] else gaps[1:]


def gap_split(rest: list[str]) -> dict:
    """One open question as one line, the others behind 'and {n} more the documents do not say'.
    The line is the first gap that reads plainly (none of the words the surface avoids, no field
    names); the first gap when none does. When the line is cut, its full text heads the folded list."""
    if not rest:
        return {"first": "", "more": [], "label": ""}
    pick = next((i for i, g in enumerate(rest) if not AVOID.search(g)), 0)
    first = brief.first_sentence(rest[pick])
    others = rest[:pick] + rest[pick + 1:]
    more = others if first == rest[pick] else [rest[pick], *others]
    n = len(rest) - 1
    label = f"and {n} more the documents do not say" if n else ("Read in full" if more else "")
    return {"first": first, "more": more, "label": label}


def box_extra(cover: dict) -> str:
    """With no report, the stock tile already shows the flags; the amber box adds only what is left
    (the story's longest estimate so far)."""
    text = cover.get("box") or ""
    for flag in cover.get("flags") or []:
        text = text.replace(flag, "")
    return " ".join(text.split())


def buy_cells(row: dict) -> list[str]:
    """One compact row of 'What we buy': part, maker, source, reorder time."""
    return [row["part"][:1].upper() + row["part"][1:], row["maker"], row["source"], row["reorder"]]


def choices_of(ticks: dict[int, bool], owner: str, due: date) -> list[dict]:
    """The decision form's choices: one owner and one due date for every ticked option."""
    return [{"n": n, "do": do, "owner": owner, "due": due} for n, do in ticks.items()]


def case_of(s: dict, alert: dict) -> dict | None:
    return next((c for c in s["cases"] if alert["alert_id"] in c["alert_ids"]), None)


# Rendering

# One glyph per event type of docs/decisions.md section 1 (docs/ux-plan.md section 9, item 4): 20px box,
# one colour (currentColor), 1.5px strokes, no fill except the flame. Shown next to the words, never
# instead of them, so each is aria-hidden.
_STROKE = 'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"'
MARKS = {
    "site_incident": ('<path d="M10 2.2c.9 2.7 4.3 4.6 4.3 9a4.3 4.3 0 0 1-8.6 0c0-2.3 1.3-3.7 2.4-5 .2 1.7 '
                      '.9 2.5 1.9 2.7-.5-2.2-.6-4.4 0-6.7Z" fill="currentColor"/>'),
    "natural_hazard": f'<path d="M11.2 2.5 5 11h4.6l-1 6.5L15 9h-4.6l.8-6.5Z" {_STROKE}/>',
    "logistics": f'<path d="M3 11.5h14l-2.2 4.5H5.2L3 11.5Z M7 11.5V8h5.5v3.5 M9.5 8V5.5" {_STROKE}/>',
    "trade_policy": (f'<rect x="3" y="5" width="14" height="10" rx="1.5" {_STROKE}/>'
                     f'<circle cx="13" cy="10" r="2.2" {_STROKE}/><path d="M5.6 8.5h3.6M5.6 11.5h2.6" {_STROKE}/>'),
    "labour": (f'<path d="M7.5 10.5V4.8a1 1 0 0 1 2 0V9.5 M9.5 9V3.8a1 1 0 0 1 2 0V9.5 M11.5 9.5V4.8a1 1 0 0 1 2 0V10.5 '
               f'M13.5 10.5V7.8a1 1 0 0 1 2 0v4c0 3.3-2.2 5.7-5.3 5.7-2.2 0-3.6-1.1-4.6-2.9l-1.9-3.4a1 1 0 0 1 '
               f'1.7-1l1.6 2.2" {_STROKE}/>'),
    "financial": (f'<rect x="4.5" y="9" width="11" height="8" rx="1.5" {_STROKE}/>'
                  f'<path d="M7 9V6.5a3 3 0 0 1 6 0V9" {_STROKE}/>'),
    "cyber": (f'<ellipse cx="10" cy="11.8" rx="3.4" ry="4.4" {_STROKE}/><path d="M8.1 7.4a1.9 1.9 0 0 1 3.8 0 '
              f'M10 7.6v8.6 M6.6 10.3H3.6 M6.6 13.6H3.9 M13.4 10.3h3 M13.4 13.6h2.7 M7.2 8.2 5.4 6.4 M12.8 8.2l1.8-1.8" '
              f'{_STROKE}/>'),
    "other": f'<circle cx="10" cy="10" r="2.6" {_STROKE}/>',
}


def mark(event_type: str | None, size: int = 18) -> str:
    """The glyph of an event type as inline SVG; an unknown or missing type gets the dot of "other"."""
    body = MARKS.get(event_type or "other", MARKS["other"])
    return (f'<svg class="sdm-mark" xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 20 20" aria-hidden="true" focusable="false">{body}</svg>')


def story_kind(s: dict) -> str:
    """The event type of a story: its key warning's, else the commonest among its warnings, else "other"."""
    alerts = s.get("alerts") or []
    key = s.get("card", {}).get("key_alert")
    for a in alerts:
        if a.get("alert_id") == key and a.get("triage", {}).get("event_type"):
            return a["triage"]["event_type"]
    kinds = [a["triage"]["event_type"] for a in alerts if a.get("triage", {}).get("event_type")]
    return max(sorted(set(kinds)), key=kinds.count) if kinds else "other"


def _h(text: str) -> None:
    ui.html_block(f'<div class="sdm-b-h">{ui.esc(text)}</div>')


def _p(text: str, cls: str = "sdm-b-p") -> None:
    ui.html_block(f'<div class="{cls}">{ui.esc(text)}</div>')


def _badge(text: str, colour: str) -> str:
    return f'<span class="sdm-badge" style="background:{colour}">{ui.esc(text)}</span>'


def _headline(v: dict, inline: bool) -> None:
    """Short headline (the v2 sentence on hover), severity word and date, then the real news line."""
    h, n = v["headline"], v["news"]
    cls = "sdm-b-headline inline" if inline else "sdm-b-headline"
    ui.html_block(f'<div class="{cls}" title="{ui.esc(h.get("long", ""))}">{ui.esc(h["text"])}</div>'
                  f'<div class="sdm-b-meta">{mark(h.get("event_type"))}{ui.severity_badge(h["severity"])} '
                  f'{ui.esc(h["date"])}</div>')
    title = (f'<a href="{ui.esc(n["url"])}" target="_blank" rel="noopener">{ui.esc(n["headline"])}</a>'
             if n["url"] else ui.esc(n["headline"]))
    ui.html_block(f'<div class="sdm-b-news">News: &ldquo;{title}&rdquo;, {ui.esc(news_tail(n, h["date"]))}</div>')


def _numbers(v: dict) -> None:
    """The big numbers, then the short notices that qualify them: low confidence, the flags, and with
    no report the story's estimate that still stands."""
    c = v["cover"]
    preview.numbers_row(v["numbers"])
    if c["low_confidence"]:
        ui.html_block(f'<div class="sdm-b-meta">{_badge("low confidence", LOW_CONFIDENCE)}</div>')
    if c["state"] == "none":
        extra = box_extra(c)
        if extra:
            ui.html_block(f'<div class="sdm-amber">{ui.esc(extra)}</div>')
        return
    for f in c["flags"]:
        if not f.startswith("The monitor was not confident"):
            ui.html_block(f'<div class="sdm-b-gap">{ui.esc(f)}</div>')


def _what_happened(v: dict) -> None:
    if v["what_happened"]:
        with st.expander(H_WHAT):
            _p(v["what_happened"])


def _buy(v: dict) -> None:
    if not v["buy_rows"]:
        return
    _h(H_BUY)
    cells = []
    for row in v["buy_rows"]:
        part, maker, source, reorder = (ui.esc(x) for x in buy_cells(row))
        only = " only" if row["source"] == "only supplier" else ""
        cells.append(f'<div class="part">{part}</div><div>{maker}</div><div class="src{only}">{source}</div>'
                     f'<div>{reorder}</div>')
    ui.html_block(f'<div class="sdm-b-buy">{"".join(cells)}</div>')


def _stock(v: dict, s: dict, alert: dict) -> None:
    """The bars; every sentence behind them goes into 'How the numbers add up'."""
    c = v["cover"]
    if c["state"] == "none":
        return
    report = brief.report_of(alert) or {}
    lane = report.get("outage_days") is None and bool(report.get("lane_ids"))
    case = case_of(s, alert)
    start = case["opened"] if case and case.get("opened") and case["opened"] <= alert["date"] else alert["date"]
    _h(H_STOCK_LANE if lane else H_STOCK)
    svg = brief.bars_svg(c["bars"], row_h=46 if c["state"] == "gap" else 38, start=start, today=alert["date"],
                         stop_word="delay" if lane else "stop")
    ui.html_block(f'<div class="sdm-b-bars">{svg}</div>')
    with st.expander(H_ADD_UP):
        items = "".join(f'<li><b>{ui.esc(b["product"])}</b>: {ui.esc(t)}</li>' for b, t in zip(c["bars"], c["sentences"]))
        _p(c["total"], "sdm-b-total")
        ui.html_block(f'<ul class="sdm-b-list">{items}</ul>')
        _p(c["depends"])
        if c["estimates"]:
            items = "".join(f"<li>{ui.esc(e)}</li>" for e in c["estimates"])
            ui.html_block('<div class="sdm-b-small">Other estimates in this story:</div>'
                          f'<ul class="sdm-b-list">{items}</ul>')


def _options(v: dict, p: str) -> None:
    _h(H_TODO)
    if not v["cards"]:
        _p(NO_OPTIONS)
    for o in v["cards"]:
        with st.container(border=True, key=f"sdmopt_{p}_{o['n']}"):
            rests = rests_line(o["sources_short"])
            ui.html_block(f'<div class="sdm-b-opt"><div class="t"><span class="n">{o["n"]}.</span>'
                          f'{ui.esc(o["headline"])}</div><div class="act">{ui.esc(o["line"])}</div>'
                          + (f'<div class="rests">{ui.esc(rests)}</div>' if rests else "") + "</div>")
            if o["gap_line"]:
                ui.html_block(f'<div class="sdm-b-gap">Not in the documents: {ui.esc(o["gap_line"])}</div>')
            with st.expander(clause_label(o)):
                _p(o["action"])
                for r in o["rests_on"]:
                    ui.html_block(f'<div class="sdm-b-lab">{ui.esc(r["label"])}</div>'
                                  f'<div class="sdm-b-quote">&ldquo;{ui.esc(r["text"])}&rdquo;</div>')
                for g in option_more_gaps(o):
                    ui.html_block(f'<div class="sdm-b-gap">Not in the documents: {ui.esc(g)}</div>')


def _gaps(rest: list[str]) -> None:
    _h(H_OPEN)
    g = gap_split(rest)
    if not g["first"]:
        _p(NO_GAPS)
        return
    _p(g["first"])
    if g["more"]:
        with st.expander(g["label"]):
            ui.html_block('<ul class="sdm-b-list">' + "".join(f"<li>{ui.esc(x)}</li>" for x in g["more"]) + "</ul>")


def _decision(v: dict, s: dict, alert: dict, p: str) -> None:
    """One checkbox per option, one row for owner, due date, name and comment, the three buttons and
    the cost line; the banner when a decision exists."""
    company = ui.company()
    _h(H_DECISION)
    ui.html_block(f'<div class="sdm-b-drafts">{ui.esc(DRAFTS)}</div>')
    flash_key = f"{p}_flash"
    if st.session_state.get(flash_key):
        ui.html_block(f'<div class="sdm-b-flash">{ui.esc(st.session_state[flash_key])}</div>')
    existing = ui.decisions(s["run"]).get((alert["alert_id"], alert["item_id"]))
    if existing:
        cls = "sdm-b-banner reject" if existing.action == "reject" else "sdm-b-banner"
        edited = (f'<div class="sdm-b-edited">{ui.esc(existing.edited_note)}</div>'
                  if existing.action == "edit" and existing.edited_note else "")
        ui.html_block(f'<div class="{cls}">{ui.esc(banner_text(existing))}{edited}</div>')

    ticks = {o["n"]: st.checkbox(f"{o['n']}. {o['headline']}", value=True, key=f"{p}_do{o['n']}")
             for o in v["cards"]}
    c1, c2, c3, c4 = st.columns([1.2, 1, 1.2, 1.6])
    owner = c1.text_input("Owner", value=PURCHASING, key=f"{p}_owner")
    due = c2.date_input("Due", value=due_default(alert["date"]), key=f"{p}_due", format="DD/MM/YYYY")
    name = c3.text_input("Name", value=ui.param("reviewer", "") or "", placeholder="Your name", key=f"{p}_name")
    comment = c4.text_input("Comment", placeholder="Optional", key=f"{p}_comment")
    choices = choices_of(ticks, owner, due)
    edit_key = f"{p}_editing"
    if st.session_state.get(edit_key):
        st.text_area("The draft, to edit before approving", value=note_plain(v, alert, company), height=260,
                     key=f"{p}_edited")

    b1, b2, b3, _ = st.columns([1.3, 1.3, 1, 2])
    clicked = None
    if b1.button("Approve selected", type="primary", key=f"{p}_approve"):
        clicked = "approve"
    if b2.button("Edit and approve", key=f"{p}_edit"):
        clicked = "edit"
    if b3.button("Reject", key=f"{p}_reject"):
        clicked = "reject"
    if clicked:
        error = _record(clicked, name, comment, choices, v, s, alert, p)
        if error:
            ui.html_block(f'<div class="sdm-b-error">{ui.esc(error)}</div>')
    ui.html_block(f'<div class="sdm-b-small">{ui.esc(v["cost"])}</div>')


def _record(action: str, name: str, comment: str, choices: list[dict], v: dict, s: dict, alert: dict,
            p: str) -> str | None:
    """Record one click; returns an inline message when it cannot be recorded yet."""
    if not (name or "").strip():
        return NO_NAME
    numbers, owner, due = merge_choices(choices)
    edit_key = f"{p}_editing"
    edited = None
    if action == "edit":
        if not st.session_state.get(edit_key):
            st.session_state[edit_key] = True
            st.rerun()
        edited = (st.session_state.get(f"{p}_edited") or "").strip()
        if not edited:
            return "The edited draft is empty."
    if action in ("approve", "edit") and not numbers:
        return NO_OPTION
    if action == "reject":
        numbers, owner, due = None, None, None
    inbox.record_decision(alert["alert_id"], action, name.strip(), comment, edited, run=ui.run_key(s["run"]),
                          item_id=alert["item_id"], options=numbers, owner=owner, due=due)
    st.session_state[edit_key] = False
    st.session_state[f"{p}_flash"] = flash_text(name.strip(), date.today(), supplier_words(alert, ui.company()))
    st.rerun()
    return None


def _why(v: dict, alert: dict) -> None:
    company = ui.company()
    w = v["why"]
    with st.expander("Why it thinks so"):
        ui.html_block(f'<div class="sdm-b-small">{ui.esc(WHY_CAPTION)}</div>')
        conf = f" ({w['confidence']})" if w["confidence"] else ""
        ui.html_block(f'<div class="sdm-b-p"><b>First read{ui.esc(conf)}:</b> '
                      f'{ui.esc(reason_text(w["rationale"], company))}</div>')
        if w["exposure_reasoning"]:
            ui.html_block(f'<div class="sdm-b-p"><b>How it picked what to look up:</b> '
                          f'{ui.esc(reason_text(w["exposure_reasoning"], company))}</div>')
        ui.html_block(f'<div class="sdm-b-p"><b>Clauses found {w["found"]}, cited {w["cited"]}</b></div>')
        rows = "".join(
            f'<tr><td>{ui.esc(c["label"])}{"<span class=sdm-b-tag>" + ui.esc(W.OLD_VERSION) + "</span>" if c["old"] else ""}'
            f'</td><td>{"<span class=sdm-b-tick>&#10003; cited</span>" if c["cited"] else "not cited"}</td></tr>'
            for c in w["clauses"])
        if rows:
            ui.html_block(f'<table class="sdm-b-table"><tr><th>Clause</th><th>In the draft</th></tr>{rows}</table>')
        ui.html_block(f'<div class="sdm-b-small">{ui.esc(_eval()["citations"])}</div>')


def _trace(v: dict, s: dict, alert: dict) -> None:
    with st.expander("Trace"):
        rows = "".join(f'<tr><td>{ui.esc(r["step"])}</td><td>{ui.esc(r["form"])}</td><td>{ui.esc(r["model"])}</td>'
                       f'<td>{ui.esc(r["requests"])}</td><td>{ui.esc(r["tokens"])}</td><td>{ui.esc(r["latency"])}</td></tr>'
                       for r in step_rows(alert))
        ui.html_block('<div class="sdm-b-p"><b>Model calls</b></div><table class="sdm-b-table"><tr><th>Step</th>'
                      '<th>Answer form</th><th>Model</th><th>Budget</th><th>Tokens</th><th>Time</th></tr>'
                      f'{rows}</table>')
        # Tool calls and codes go through st.code: they hold the IDs, which stay out of the page's text.
        calls = alert.get("tool_calls") or []
        ui.html_block(f'<div class="sdm-b-p"><b>Tool calls ({len(calls)})</b></div>')
        for t in calls:
            st.code(f"{t['tool_name']} {t.get('args', '')}\n{t.get('result') or ''}", language=None, wrap_lines=True)
        ids = alert["linked_ids"]
        linked = ", ".join([*ids["supplier_ids"], *ids["site_ids"], *ids["lane_ids"]]) or "none"
        codes = (f"warning {alert['alert_id']}, news item {alert['item_id']}, case {alert.get('case_id') or 'none'}, "
                 f"run {ui.run_key(s['run'])}, linked {linked}")
        ui.html_block(f'<div class="sdm-b-p"><b>Cost:</b> {ui.esc(brief.usd(alert.get("cost_usd", 0.0)))}</div>'
                      '<div class="sdm-b-p"><b>Codes, for anyone checking the data:</b></div>')
        st.code(codes, language=None, wrap_lines=True)
        ui.html_block(f'<div class="sdm-b-small">{ui.esc(MCP_LINE)}</div>'
                      f'<div class="sdm-b-small">{ui.esc(_eval()["footer"])}</div>')


def render_brief(s: dict, alert: dict, *, key: str, inline: bool = False) -> None:
    """Render the brief of one warning of story s. key prefixes widget keys (several briefs can share
    a page); inline=True draws a smaller headline (Home and Story now show app/preview.py instead)."""
    v = ui.view_of(s, alert)
    p = f"{key}_{s['story']}_{alert['alert_id']}"
    rest = brief.options_view(alert, ui.company())[1]
    ui.html_block(CSS)
    with st.container(key=f"sdmbrief_{p}"):
        _headline(v, inline)
        _numbers(v)
        _what_happened(v)
        _buy(v)
        _stock(v, s, alert)
        _options(v, p)
        _gaps(rest)
        _decision(v, s, alert, p)
        _why(v, alert)
        _trace(v, s, alert)
