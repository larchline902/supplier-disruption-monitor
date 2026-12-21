"""The story timeline (docs/ux-plan.md section 3, Story), without Streamlit so tests can call it.

Builds the timeline points of one story from the committed item log, lays them out with
brief.timeline_layout, draws them with brief.timeline_svg and adds the stepped line of the
longest stop reported so far (brief.longest_so_far). Every date and number is read from the
committed runs, the corpus and the ground truth; the only arithmetic is placing marks on the axis.
"""
import html

from sdm import brief
from sdm import words as W
from sdm.company import Company

WIDTH = 900
PAD = 40
# Legend labels (at most three words) and the sentence behind each, shown on hover.
LEGEND = ("news kept quiet", "warning", "official impact day")
LEGEND_HOVER = ("News we read and kept quiet.", "A warning, coloured by how serious it is.",
                "The day it hit officially, from the ground truth; hover the dashed line for the outlet.")
RING = "no stock estimate"
RING_HOVER = "A hollow red ring is a warning where the monitor could not say how long our stock lasts."
SELECTED_FILL = "#E3F0EC"

# Labels on the page, each at most three words.
STOP_HEADING = "Longest reported stop"
NO_STOP = "none reported"
SLIDER_LABEL = "What Talgrat knew"
SLIDER_HELP = ("What did Talgrat know on each day? Move the slider to step through the warnings; the dots above "
               "are for reading. Named stops mark a change: a new stop length, severity or stage.")
OTHER_STORIES = "Other stories"


# Which items belong to a story, and the count line

def story_rows(story_id: str, rows: list[dict], lookalikes: dict[str, str]) -> list[dict]:
    """Items of the story's run that are about the story: corpus disruption_id is the story or the
    item is a look-alike of it. A live story takes every item of its run."""
    if W.is_live(story_id):
        return list(rows)
    return [r for r in rows if r.get("disruption_id") == story_id or lookalikes.get(r["item_id"]) == story_id]


def counts(story_id: str, rows: list[dict], alerts: list[dict], lookalikes: dict[str, str]) -> dict:
    """n read, k warnings, m kept quiet, j look-alikes among the quiet ones."""
    quiet = [r for r in rows if not r.get("alert")]
    return {"read": len(rows), "warnings": len(alerts), "quiet": len(rows) - len(alerts),
            "lookalikes": sum(1 for r in quiet if lookalikes.get(r["item_id"]) == story_id)}


def count_sentence(c: dict) -> str:
    return brief.count_line(c["read"], c["warnings"], c["quiet"], c["lookalikes"])


# Header

def last_update(story: dict) -> str:
    """The latest case update of the story, else its last warning date (ISO)."""
    dates = [c["updated"] for c in story.get("cases", []) if c.get("updated")]
    dates += [a["date"] for a in story.get("alerts", [])]
    return max(dates) if dates else ""


def outcome_parts(sentence: str) -> list[tuple[str, str]]:
    """'Monitor: ... World: ...' as [('Monitor', '...'), ('World', '...')]; one unlabelled part otherwise."""
    if not sentence:
        return []
    out = []
    rest = sentence.strip()
    if " World: " in rest:
        first, world = rest.split(" World: ", 1)
        parts = [first, "World: " + world]
    else:
        parts = [rest]
    for p in parts:
        label, sep, text = p.partition(": ")
        if sep and label in ("Monitor", "World"):
            out.append((label, text.strip()))
        else:
            out.append(("", p.strip()))
    return out


# Timeline points

def on_axis(rows: list[dict], truth: dict | None) -> tuple[list[dict], list[dict]]:
    """The axis ends at the recovery date: quiet news after it is left off the line (and listed
    with the quiet news instead). Warnings always stay on the line."""
    rec = (truth or {}).get("recovery")
    if not rec:
        return list(rows), []
    shown = [r for r in rows if r.get("alert") or r["date"] <= rec]
    later = [r for r in rows if not r.get("alert") and r["date"] > rec]
    return shown, later


def later_sentence(later: list[dict]) -> str:
    """The note at the top of the quiet list: how many of its items came after the recovery and so
    are not on the timeline."""
    if not later:
        return ""
    n = len(later)
    what = "1 of these came" if n == 1 else f"{n} of these came"
    verb = "is" if n == 1 else "are"
    return f"{what} after it was back to normal, so {'it' if n == 1 else 'they'} {verb} not on the timeline."


def points(rows: list[dict], alerts: list[dict]) -> list[dict]:
    """One point per item: quiet news as hollow dots, warnings filled by severity, a red ring for a
    warning without a stock estimate. Hover text: date words and the headline."""
    by_item = {a["item_id"]: a for a in alerts}
    out = []
    for r in rows:
        a = by_item.get(r["item_id"]) if r.get("alert") else None
        when = brief.date_words(r["date"])
        if a:
            sev = a["triage"]["severity"] or 3
            no_estimate = brief.cover_state(a) == "none"
            title = f"{when}, warning ({W.SEVERITY[sev]}): {r.get('headline', '')}"
            if no_estimate:
                title += ". The monitor could not say how long our stock lasts."
            out.append({"date": r["date"], "kind": "warning", "severity": sev, "no_estimate": no_estimate,
                        "title": title, "order": 1, "alert_id": a["alert_id"]})
        else:
            out.append({"date": r["date"], "kind": "quiet", "title": f"{when}, kept quiet: {r.get('headline', '')}",
                        "order": 0})
    return out


def axis_dates(truth: dict | None) -> list[str]:
    """Ground-truth dates the axis must reach: the official impact date and the recovery date."""
    if not truth:
        return []
    return [d for d in (truth.get("official"), truth.get("recovery")) if d]


def layout(pts: list[dict], truth: dict | None, width: int = WIDTH) -> dict:
    """brief.timeline_layout over the points plus the ground-truth dates; the date anchors give the
    axis its extent and are removed before drawing, so they never show as dots."""
    anchors = [{"date": d, "kind": "anchor", "order": 99} for d in axis_dates(truth)]
    lay = brief.timeline_layout(pts + anchors, width=width, pad=PAD)
    lay["points"] = [p for p in lay["points"] if p["kind"] != "anchor"]
    return lay


def end_label(truth: dict | None, lay: dict) -> str:
    """'(back to normal)' when the axis ends on the recovery date, '(still ongoing)' when there is none."""
    if not truth or not lay.get("x_of"):
        return ""
    last = max(lay["x_of"])
    if truth.get("recovery") is None:
        return "(still ongoing)"
    return "(back to normal)" if last == truth["recovery"] else ""


def official_title(truth: dict | None) -> str:
    if not truth or not truth.get("official"):
        return ""
    return (f"The day it hit officially: {brief.date_words(truth['official'])}, "
            f"reported by {truth.get('official_source', '')}")


def _extras(lay: dict, truth: dict | None, selected_date: str | None, base: int) -> tuple[str, str]:
    """SVG drawn under the dots (the band of the chosen warning) and over them (the recovery tick)."""
    x_of = lay.get("x_of", {})
    under, over = "", ""
    if selected_date and selected_date in x_of:
        x = x_of[selected_date]
        under = (f'<rect x="{x - 9}" y="6" width="18" height="{base}" rx="4" fill="{SELECTED_FILL}">'
                 f'<title>The warning you picked: {brief.date_words(selected_date)}</title></rect>')
    rec = (truth or {}).get("recovery")
    if rec and rec in x_of and rec != max(x_of):
        x = x_of[rec]
        anchor = "end" if x > lay["width"] - 120 else "start"
        dx = -4 if anchor == "end" else 4
        over = (f'<line x1="{x}" y1="{base - 6}" x2="{x}" y2="{base + 6}" stroke="#1F6F5C" stroke-width="2">'
                f'<title>Back to normal on {brief.date_words(rec)}</title></line>'
                f'<text x="{x + dx}" y="18" font-size="11" fill="#1F6F5C" text-anchor="{anchor}">back to normal '
                f'{brief.date_words(rec)}</text>'
                f'<line x1="{x}" y1="22" x2="{x}" y2="{base - 6}" stroke="#1F6F5C" stroke-width="1" '
                f'stroke-opacity="0.35"/>')
    return under, over


def thin_gap_labels(lay: dict, min_px: float = 64) -> dict:
    """Blank the length label of a long gap when it would run into the label before it; the gap
    keeps its dashed line. Returns the same layout."""
    last = None
    for g in sorted(lay["gaps"], key=lambda g: g["x1"]):
        mid = (g["x1"] + g["x2"]) / 2
        if last is not None and mid - last < min_px:
            g["label"] = ""
        else:
            last = mid
    return lay


def svg_height(lay: dict) -> int:
    """Tall enough for the highest stack of one day, and for the label above the dots."""
    top = max((p["level"] for p in lay["points"]), default=0)
    return max(120, 104 + 14 * top)


def timeline_svg(story: dict, rows: list[dict], selected_id: str | None = None, width: int = WIDTH,
                 height: int | None = None) -> tuple[str, dict]:
    """The story's timeline as inline SVG, and its layout (for the stop line underneath)."""
    truth = story.get("truth")
    pts = points(on_axis(rows, truth)[0], story["alerts"])
    lay = thin_gap_labels(layout(pts, truth, width))
    height = height or svg_height(lay)
    official = (truth or {}).get("official")
    svg = brief.timeline_svg(lay, official=official, official_title=official_title(truth),
                             end_label=end_label(truth, lay), height=height)
    selected = next((a["date"] for a in story["alerts"] if a["alert_id"] == selected_id), None)
    under, over = _extras(lay, truth, selected, height - 40)
    head_end = svg.index(">") + 1
    svg = svg[:head_end] + under + svg[head_end:-len("</svg>")] + over + "</svg>"
    return svg, lay


# The stepped line of the longest stop reported so far

def steps(alerts: list[dict]) -> list[dict]:
    """brief.longest_so_far with steps of one day merged into the last of that day."""
    out: list[dict] = []
    for s in brief.longest_so_far(alerts):
        if out and out[-1]["date"] == s["date"]:
            out[-1] = s
        else:
            out.append(s)
    return out


def money_words(at_risk: float) -> str:
    """'CHF 19.6m at risk', or 'stock covers it' when nothing is at risk; never 'CHF 0'."""
    return f"{brief.money(at_risk)} at risk" if at_risk > 0 else "stock covers it"


def step_label(step: dict) -> str:
    return f"{brief.days(step['days'])}: {money_words(step['at_risk'])}"


def stop_heading_html(st: list[dict]) -> str:
    """The heading over the stop line; with no stop length reported, 'none reported' next to it and
    the full sentence on hover."""
    head = f'<span style="font-weight:600;color:var(--ink)">{STOP_HEADING}</span>'
    if st:
        return f'<div style="margin-top:.9rem" title="{html.escape(step_sentence(st))}">{head}</div>'
    return (f'<div style="margin-top:.9rem">{head} <span class="sdm-small" style="cursor:help" '
            f'title="{html.escape(step_sentence(st))}">{NO_STOP}</span></div>')


def step_sentence(st: list[dict]) -> str:
    """The stop line in words, for reading and for screen readers."""
    if not st:
        return "None of these warnings put a length on a stop, so there is no stop line."
    parts = [f"{brief.days(s['days'])} from {brief.date_words(s['date'])} ({money_words(s['at_risk'])})" for s in st]
    return "Longest stop reported so far: " + brief.join_words(parts) + "."


def steps_svg(st: list[dict], lay: dict, rise: int = 20) -> str:
    """A stepped line on the timeline's x axis: one level per new longest stop, labelled with its
    length and money under the level. Levels are equally spaced so labels never overlap."""
    x_of = lay.get("x_of", {})
    st = [s for s in st if s["date"] in x_of]
    if not st or not x_of:
        return ""
    w = lay["width"]
    end_x = max(x_of.values())
    n, top = len(st), 12
    ys = [top + rise * (n - 1 - i) for i in range(n)]
    height = ys[0] + 20
    path = []
    for i, s in enumerate(st):
        x, y = x_of[s["date"]], ys[i]
        path.append(f"M{x} {y}" if i == 0 else f"L{x} {y}")
        nx = x_of[st[i + 1]["date"]] if i + 1 < n else end_x
        path.append(f"L{nx} {y}")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {height}" width="100%" role="img" '
           f'aria-label="Longest stop reported so far">',
           f'<path d="{" ".join(path)}" fill="none" stroke="#1B2633" stroke-width="2"/>']
    for i, s in enumerate(st):
        x, y = x_of[s["date"]], ys[i]
        anchor = "end" if x > w - 170 else "start"
        dx = -4 if anchor == "end" else 4
        colour = "#C2402D" if s["at_risk"] > 0 else "#1F6F5C"
        out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#1B2633"/>')
        out.append(f'<text x="{x + dx}" y="{y + 14}" font-size="11" fill="{colour}" text-anchor="{anchor}">'
                   f'{html.escape(step_label(s))}<title>{html.escape(step_sentence([s]))}</title></text>')
    out.append("</svg>")
    return "".join(out)


# Legend

def legend_html(has_ring: bool) -> str:
    """The three-item legend, each label at most three words with its sentence on hover; a fourth
    item for the red ring when one is on the timeline."""
    dot = ('<svg width="12" height="12" viewBox="0 0 12 12" style="vertical-align:-1px">'
           '<circle cx="6" cy="6" r="4.5" fill="#FFFFFF" stroke="#9AA7B4" stroke-width="1.5"/></svg>')
    warn = ('<svg width="12" height="12" viewBox="0 0 12 12" style="vertical-align:-1px">'
            f'<circle cx="6" cy="6" r="5" fill="{W.SEVERITY_COLOUR[4]}"/></svg>')
    line = ('<svg width="12" height="14" viewBox="0 0 12 14" style="vertical-align:-2px">'
            '<line x1="6" y1="0" x2="6" y2="14" stroke="#1B2633" stroke-width="1.5" stroke-dasharray="3 2"/></svg>')
    ring = ('<svg width="12" height="12" viewBox="0 0 12 12" style="vertical-align:-1px">'
            '<circle cx="6" cy="6" r="4.5" fill="#FFFFFF" stroke="#C2402D" stroke-width="2"/></svg>')
    marks = [(dot, LEGEND[0], LEGEND_HOVER[0]), (warn, LEGEND[1], LEGEND_HOVER[1]), (line, LEGEND[2], LEGEND_HOVER[2])]
    if has_ring:
        marks.append((ring, RING, RING_HOVER))
    items = [f'<span title="{html.escape(hover)}" style="cursor:help">{mark} {label}</span>'
             for mark, label, hover in marks]
    return '<div class="sdm-legend">' + "".join(items) + "</div>"


# Header

def header_hover(card: dict, updated: str) -> str:
    """The hover on the status word: the story's dates and its last update, in words."""
    parts = [p for p in (card.get("dates", ""),) if p]
    if updated:
        parts.append(f"last update {brief.date_words(updated)}")
    return "; ".join(parts)


def quiet_label(n: int) -> str:
    """The quiet expander's label, three words and the count."""
    return f"News kept quiet ({n})"


# The slider

def _change(a: dict, prev: dict | None) -> str:
    r = brief.report_of(a) or {}
    if prev is None:
        return "first warning"
    pr = brief.report_of(prev) or {}
    if r.get("outage_days") != pr.get("outage_days"):
        return f"stop now {brief.days(r['outage_days'])}" if r.get("outage_days") is not None else "no stock estimate"
    if a["triage"]["severity"] != prev["triage"]["severity"]:
        return W.SEVERITY.get(a["triage"]["severity"], "")
    if a["triage"]["signal_stage"] != prev["triage"]["signal_stage"]:
        return W.STAGES.get(a["triage"]["signal_stage"], "")
    short = [p for p in r.get("products", []) if p["gap_days"] > 0]
    if not short:
        return "no product short"
    return "1 product short" if len(short) == 1 else f"{len(short)} products short"


def slider_labels(alerts: list[dict]) -> dict[str, str]:
    """Alert ID to its stop label: date words, the change at a turning point ('30 Mar 2021, stop now
    120 days'), and which warning of the day when one day has several."""
    turning = set(brief.turning_points(alerts))
    ordered = sorted(alerts, key=lambda a: (a["date"], a["alert_id"]))
    per_day: dict[str, int] = {}
    labels, prev = {}, None
    for a in ordered:
        per_day[a["date"]] = per_day.get(a["date"], 0) + 1
        nth = per_day[a["date"]]
        label = brief.date_words(a["date"])
        if nth > 1:
            label += f" ({ORDINALS.get(nth, str(nth))} that day)"
        if a["alert_id"] in turning:
            change = _change(a, prev)
            if change:
                label += f", {change}"
        labels[a["alert_id"]] = label
        prev = a
    return labels


ORDINALS = {2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth"}


def selected_alert(alerts: list[dict], wanted: str | None, default: str | None) -> str | None:
    """The alert ID from the URL when it belongs to the story, else the story's key warning."""
    ids = [a["alert_id"] for a in alerts]
    if wanted in ids:
        return wanted
    if default in ids:
        return default
    return ids[0] if ids else None


# Quiet items

def quiet_rows(story_id: str, rows: list[dict], lookalikes: dict[str, str], reasons: dict[str, str],
               company: Company) -> list[dict]:
    """Items of the story kept quiet, look-alikes first, then by date; each with the monitor's reason."""
    out = []
    for r in rows:
        if r.get("alert"):
            continue
        is_like = lookalikes.get(r["item_id"]) == story_id
        out.append({"date": r["date"], "when": brief.date_words(r["date"]), "headline": r.get("headline", ""),
                    "outlet": r.get("outlet", ""), "url": r.get("url", ""), "lookalike": is_like,
                    "reason": brief.quiet_reason(reasons.get(r["item_id"], ""), company)})
    return sorted(out, key=lambda q: (not q["lookalike"], q["date"], q["headline"]))
