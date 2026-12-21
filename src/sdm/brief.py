"""Plain-language views of the committed runs for the app (docs/ux-plan.md sections 3 and 5).

Pure functions, no Streamlit and no model: every number comes from the committed alerts, cases,
company data, corpus, documents, ground truth and evaluation files that the caller passes in.
The only arithmetic is formatting and adding up stock days along the bill of materials.
"""
import html
import re
from datetime import date

from sdm import words as W
from sdm.company import Company

CODE_RE = re.compile(r"\b(S\d{2}|SS\d{2}|PT\d{2}|P[1-5]|L[1-5]|CASE-\d+|ALERT-\d+|D[1-5]-\d+|DX-\d+)\b")
CLAUSE_RE = re.compile(r"\b(?:[A-Z]{2}-[A-Z0-9]+(?:-\d{4})?:)?C-[A-Z]{1,3}\d{0,2}-[A-Z]{1,4}-\d+\b|\b[A-Z]{2}-[A-Z]{2,3}\d{0,2}-preamble\b")
NUMBER_WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
STEP_LIMITS = {"triage": 3, "exposure": 8, "note": 3, "followup": 4}


# Formatting

def date_words(d: str | date | None) -> str:
    """'30 Mar 2021'. Empty for no date, as for a live item that raised no warning."""
    if not d:
        return ""
    d = date.fromisoformat(d) if isinstance(d, str) else d
    return f"{d.day} {d.strftime('%b')} {d.year}"


def money(chf: float) -> str:
    """CHF as the plan writes it: 'CHF 162m', 'CHF 19.6m', 'CHF 0.44m', 'CHF 571'."""
    if chf >= 1e8:
        return f"CHF {chf / 1e6:.0f}m"
    if chf >= 1e6:
        return f"CHF {chf / 1e6:.1f}m".replace(".0m", "m")
    if chf >= 1e5:
        return f"CHF {chf / 1e6:.2f}m"
    return f"CHF {chf:,.0f}"


def usd(x: float) -> str:
    return f"USD {x:.3f}"


def join_words(items: list[str]) -> str:
    items = [i for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def days(n: int) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


# Names

def supplier_name(sid: str) -> str:
    return W.SUPPLIERS.get(sid, "a supplier")


def site_name(site_id: str) -> str:
    return W.SITES.get(site_id, "one of its factories")


def doc_name(doc_id: str, company: Company) -> str:
    """Plain name of a document: playbooks and policies from words, contracts by supplier."""
    base = doc_id.removesuffix("-2018")
    if base in W.DOCUMENTS:
        return W.DOCUMENTS[base]
    sid = base.removeprefix("CT-")
    template = W.SECOND_SOURCE if sid in W.SECOND_SOURCE_SUPPLIERS else W.CONTRACT
    return template.format(supplier=supplier_name(sid))


def source_label(source: dict, company: Company) -> str:
    """'Our contract with Renesas, clause 1: Scope: part and site' for one stored source."""
    name = doc_name(source["doc_id"], company)
    cid = source["clause_id"]
    if cid.endswith("-preamble"):
        label = f"{name}, {W.INTRODUCTION}"
    else:
        number = cid.split(":")[-1].rsplit("-", 1)[-1]
        label = f"{name}, clause {number}: {plain_heading(source['heading'])}"
    if source.get("superseded"):
        label += f" ({W.OLD_VERSION})"
    return label


def plain_text(text: str, company: Company, sources: list[dict] | None = None) -> str:
    """Model or document text with codes replaced by names and source markers removed."""
    if not text:
        return ""
    by_id = {s["clause_id"]: s for s in (sources or [])}

    def clause(m: re.Match) -> str:
        s = by_id.get(m.group(0))
        if s:
            return source_label(s, company)
        doc = m.group(0).split(":")[0] if ":" in m.group(0) else None
        return doc_name(doc, company) if doc else "the cited clause"

    text = CLAUSE_RE.sub(clause, text)
    text = re.sub(r"\s?(\[\d+\])+", "", text)
    text = re.sub(r"\bSS\d{2}\b", lambda m: site_name(m.group(0)), text)
    text = re.sub(r"\bPT\d{2}\b", lambda m: W.PARTS.get(m.group(0), "a part"), text)
    text = re.sub(r"\bS\d{2}\b", lambda m: supplier_name(m.group(0)), text)
    text = re.sub(r"\bP[1-5]\b", lambda m: W.PRODUCTS[m.group(0)], text)
    text = re.sub(r"\bL[1-5]\b", lambda m: W.LANES[m.group(0)], text)
    text = re.sub(r"\b(CASE|ALERT)-\d+\b", "", text)
    return re.sub(r"\s{2,}", " ", text).strip()


def flag_sentence(flag: str) -> str:
    for start, sentence in W.FLAGS.items():
        if flag.startswith(start):
            return sentence
    return "A person should check this one."


# Parts and stock

def report_of(alert: dict) -> dict | None:
    return ((alert.get("exposure") or {}).get("report")) or None


def affected_part_ids(alert: dict, company: Company) -> list[str]:
    """Affected parts from the report; without one, the parts the linked suppliers and sites make."""
    report = report_of(alert)
    if report:
        return [p["part_id"] for p in report["affected_parts"]]
    ids = alert["linked_ids"]
    out = [p.part_id for p in company.parts.values()
           if p.primary_supplier_id in ids["supplier_ids"] or p.primary_site_id in ids["site_ids"]
           or p.inbound_lane_id in ids["lane_ids"]]
    return out


def cover_path(company: Company, part_id: str, product_id: str) -> list[tuple[str, int]]:
    """The stock segments along the shortest bill-of-materials path from part to product:
    [(words, days), ...], part first, finished goods last. They add up to the report's cover."""
    best: list[tuple[str, int]] | None = None

    def walk(child: str, segs: list[tuple[str, int]]) -> None:
        nonlocal best
        for line in company.bom:
            if line.child_id != child:
                continue
            parent = line.parent_id
            if parent == product_id:
                path = segs + [(W.PRODUCT_STOCK[parent], company.products[parent].finished_goods_days)]
                if best is None or sum(d for _, d in path) < sum(d for _, d in best):
                    best = path
            elif parent in company.parts:
                walk(parent, segs + [(W.PART_STOCK[parent], company.parts[parent].inventory_days)])

    walk(part_id, [(W.PART_STOCK[part_id], company.parts[part_id].inventory_days)])
    return best or []


def cover_state(alert: dict) -> str:
    """'gap' when a product runs short, 'no_gap' when stock covers the stop, 'none' without a report."""
    report = report_of(alert)
    if not report:
        return "none"
    return "gap" if any(p["gap_days"] > 0 for p in report["products"]) else "no_gap"


def stop_phrase(report: dict, company: Company) -> str:
    if report.get("outage_days") is not None:
        return f"{report['outage_days']} days"
    lanes = report.get("lane_ids") or []
    extra = {company.lanes[lane].cape_extra_days for lane in lanes if company.lanes[lane].cape_extra_days}
    if extra:
        return f"{max(extra)} extra days at sea"
    return "the reported stop"


def cover_sentence(product: dict, report: dict, company: Company, outlet: str) -> str:
    """'Covered 75 days (45 days of chips + 10 of controller boards + 20 of finished motors). The stop
    is put at 120 days, the monitor's reading of Reuters. 45 days short: CHF 11.8m.'"""
    segs = cover_path(company, product["driving_part_id"], product["product_id"])
    parts = [f"{segs[0][1]} days of {segs[0][0]}"] + [f"{d} of {w}" for w, d in segs[1:]]
    text = f"Covered {product['cover_days']} days ({' + '.join(parts)})."
    affected = {p["part_id"]: p for p in report["affected_parts"]}
    ap = affected.get(product["driving_part_id"], {})
    if report.get("outage_days") is not None:
        text += f" The stop is put at {report['outage_days']} days, the monitor's reading of {outlet}."
    else:
        text += f" The route adds {stop_phrase(report, company)}."
    if ap.get("capped_by_alternative"):
        weeks = company.parts[ap["part_id"]].alt_qualification_weeks
        alt = supplier_name(ap["capped_by_alternative"])
        if ap["effective_outage_days"] < ap["outage_days"]:
            text += (f" A second supplier ({alt}) can be used after {weeks} weeks, so the stop counts at most "
                     f"{ap['effective_outage_days']} days.")
        else:
            text += f" A second supplier ({alt}) needs {weeks} weeks before its parts can be used, longer than the stop."
    if product["gap_days"] > 0:
        text += f" {days(product['gap_days'])} short: {money(product['revenue_at_risk_chf'])}."
    else:
        text += " No shortfall."
    return text


def bar_rows(alert: dict, company: Company) -> list[dict]:
    """One row per product of the report: name, stock segments, stop length, gap and money."""
    report = report_of(alert)
    if not report:
        return []
    affected = {p["part_id"]: p for p in report["affected_parts"]}
    rows = []
    for p in report["products"]:
        segs = cover_path(company, p["driving_part_id"], p["product_id"])
        ap = affected.get(p["driving_part_id"], {})
        rows.append({"product": W.PRODUCTS[p["product_id"]], "segments": segs, "cover_days": p["cover_days"],
                     "stop_days": ap.get("effective_outage_days", 0), "gap_days": p["gap_days"],
                     "at_risk": p["revenue_at_risk_chf"]})
    return rows


# Headline

def _who(alert: dict, company: Company) -> tuple[str, list[str]]:
    ids = alert["linked_ids"]
    makers = [s for s in ids["supplier_ids"] if s not in W.CARRIERS]
    if not makers:
        makers = list(dict.fromkeys(company.sites[s].supplier_id for s in ids["site_ids"] if s in company.sites))
    if len(makers) <= 2:
        return join_words([supplier_name(s) for s in makers]), makers
    commodity = {p.commodity for p in company.parts.values() if p.primary_supplier_id in makers}
    word = "magnet" if commodity == {"rare-earth magnets"} else "chip" if commodity == {"semiconductors"} else ""
    count = NUMBER_WORDS.get(len(makers), str(len(makers)))
    return f"{count} of our {word + ' ' if word else ''}suppliers", makers


def _role(alert: dict, makers: list[str], company: Company) -> str:
    parts = [company.parts[p] for p in affected_part_ids(alert, company)
             if company.parts[p].primary_supplier_id in makers]
    if not parts:
        parts = [p for p in company.parts.values() if p.primary_supplier_id in makers and p.kind == "component"]
    if not parts:
        return ""
    names = join_words(list(dict.fromkeys(W.PARTS[p.part_id] for p in parts)))
    if len(makers) > 1:
        return f"who make our {names}"
    if any(p.sole_source for p in parts):
        return f"our only source for the {names}"
    return f"one of our two sources for the {names}"


def _where(alert: dict) -> str:
    sites = alert["linked_ids"]["site_ids"]
    if not sites:
        return ""
    if len(sites) == 1:
        factory, region = site_name(sites[0]).split(", ")
        return f"at its {factory} in {region}"
    places = list(dict.fromkeys(", ".join([site_name(s).split(", ")[0].split(" factor")[0], site_name(s).split(", ")[1]])
                                for s in sites))
    return f"at their factories in {join_words(places)}"


def _lane_text(lanes: list[str]) -> str:
    """'the sea route China to Rotterdam'; two sea routes to one port become 'the sea routes from
    China and Malaysia to Rotterdam'."""
    names = [W.LANES[lane] for lane in lanes]
    if len(names) > 1 and all(n.startswith("sea route ") for n in names):
        ends = {n.rsplit(" to ", 1)[1] for n in names}
        if len(ends) == 1:
            starts = [n.removeprefix("sea route ").rsplit(" to ", 1)[0] for n in names]
            return f"the sea routes from {join_words(starts)} to {ends.pop()}"
    return "the " + join_words(names)


def plain_heading(heading: str) -> str:
    """A clause heading in the app's words (document headings are ours, not quotes)."""
    for word, plain in (("sites", "factories"), ("site", "factory"), ("fabs", "factories"), ("fab", "factory"),
                        ("outages", "stops"), ("outage", "stop"), ("exposure", "what it hits"),
                        ("alerts", "warnings"), ("alert", "warning"), ("MCUs", "control chips")):
        heading = re.sub(rf"\b{word}\b", lambda m, p=plain: p.capitalize() if m.group(0)[0].isupper() else p,
                         heading, flags=re.IGNORECASE)
    heading = re.sub(r"\bPT\d{2}\b", lambda m: W.PARTS.get(m.group(0), "a part"), heading)
    heading = re.sub(r"\bS\d{2}\b", lambda m: supplier_name(m.group(0)), heading)
    return re.sub(r"\bP[1-5]\b", lambda m: W.PRODUCTS[m.group(0)], heading)


def headline(alert: dict, item: dict, company: Company) -> dict:
    """The first line of a brief, true for every alert, every token from data:
    {'text', 'long', 'severity', 'event_type', 'severity_word', 'colour', 'date'}."""
    t = alert["triage"]
    event, stage = t["event_type"] or "other", t["signal_stage"]
    ids = alert["linked_ids"]
    report = report_of(alert)
    stop = ""
    if report and report.get("outage_days") is not None and event in ("site_incident", "natural_hazard"):
        stop = f"; the stop is put at about {report['outage_days']} days"
    if event == "logistics" and ids["lane_ids"]:
        lanes = _lane_text(ids["lane_ids"])
        carried = list(dict.fromkeys(W.PART_STOCK[p.part_id] for p in company.parts.values()
                                     if p.inbound_lane_id in ids["lane_ids"] and p.kind == "component"))
        cargo = f"our {join_words(carried)}"
        if len(ids["lane_ids"]) == 1:
            lanes_carry = "which carries"
        else:
            lanes_carry = "which carry"
        carriers = [s for s in ids["supplier_ids"] if s in W.CARRIERS]
        if stage == "recovery":
            text = f"Ships are returning to {lanes}, {lanes_carry} {cargo}"
        elif stage == "impact":
            text = f"Delays on {lanes} are hitting shipments, {lanes_carry} {cargo}"
        elif carriers:
            text = f"Carriers paused sailings on {lanes}, {lanes_carry} {cargo}"
        else:
            verb = "are" if len(ids["lane_ids"]) > 1 else "is"
            text = f"{lanes} {verb} blocked or slowed, {lanes_carry} {cargo}"
    else:
        who, makers = _who(alert, company)
        plural = len(makers) > 1
        role = _role(alert, makers, company)
        where = _where(alert)
        verbs = {
            "site_incident": {"recovery": "is restarting production",
                              "impact": "cannot deliver as before" + ("" if plural else " after a fire")},
            "natural_hazard": {"recovery": "is restarting production"},
            "trade_policy": {"recovery": "sees the export controls eased"},
        }
        default = {"site_incident": "reported a fire", "natural_hazard": "shut down after a storm or power cut",
                   "trade_policy": "is hit by new export controls"}
        if event in default:
            verb = verbs[event].get(stage, default[event])
            if plural:
                verb = verb.replace("is ", "are ", 1).replace("sees ", "see ", 1).replace("cannot deliver as before",
                                                                                          "cannot deliver as before")
            subject = who if not role else f"{who}, {role},"
            text = f"{subject} {verb}"
            if where:
                text += f" {where}"
            text += stop
        else:
            text = f"{who or 'A supplier of ours'}: {item.get('headline', '')}"
    text = text[0].upper() + text[1:]
    sev = t["severity"] or 1
    return {"text": short_headline(alert, item, company), "long": text, "severity": sev, "event_type": event,
            "severity_word": W.SEVERITY[sev], "colour": W.SEVERITY_COLOUR[sev], "date": date_words(alert["date"])}


HEADLINE_MAX_WORDS = 20


def word_count(text: str) -> int:
    return len(text.split())


def _cut(text: str, max_words: int) -> str:
    """At most max_words words; a cut sentence ends with '...'. The cut falls at the last clause break
    (a comma, semicolon or 'and') in the second half of the limit, so a line does not stop mid-phrase."""
    words = text.split()
    if len(words) <= max_words:
        return text
    kept = words[:max_words]
    breaks = [i for i in range(max_words // 2, max_words)
              if kept[i].endswith((",", ";")) or (i + 1 < max_words and kept[i + 1] == "and")]
    if breaks:
        kept = kept[:breaks[-1] + 1]
    return " ".join(kept).rstrip(",;:") + "..."


def short_headline(alert: dict, item: dict, company: Company) -> str:
    """The v3 headline, at most 20 words: '{event} at {supplier}, {role}' with the stop left to the
    numbers. 'Fire at Renesas, our only source for the motor control chip.'"""
    t = alert["triage"]
    event, stage = t["event_type"] or "other", t["signal_stage"]
    ids = alert["linked_ids"]
    if event == "logistics" and ids["lane_ids"]:
        lanes = _lane_text(ids["lane_ids"])
        carried = list(dict.fromkeys(W.PART_STOCK[p.part_id] for p in company.parts.values()
                                     if p.inbound_lane_id in ids["lane_ids"] and p.kind == "component"))
        cargo = f"our route for {join_words(carried)}"
        carriers = [s for s in ids["supplier_ids"] if s in W.CARRIERS]
        if stage == "recovery":
            text = f"Ships return to {lanes}, {cargo}"
        elif stage == "impact":
            text = f"Delays on {lanes}, {cargo}"
        elif carriers:
            text = f"Carriers pause {lanes}, {cargo}"
        else:
            text = f"Blocked: {lanes}, {cargo}"
    else:
        who, makers = _who(alert, company)
        nouns = {"site_incident": "Fire at", "natural_hazard": "Storm or power cut at",
                 "trade_policy": "New export controls hit"}
        if event in nouns:
            noun = "Restart at" if stage == "recovery" else nouns[event]
            if noun == "Fire at" and len(makers) > 1:  # only one of several suppliers may have had the fire
                noun = "Production hit at"
            role = _role(alert, makers, company)
            text = f"{noun} {who}, {role}" if role else f"{noun} {who}"
            if word_count(text) > HEADLINE_MAX_WORDS:
                text = f"{noun} {who}"
        else:
            text = f"{who or 'A supplier of ours'}: {item.get('headline', '')}"
    text = text[0].upper() + text[1:]
    return _cut(text, HEADLINE_MAX_WORDS) if word_count(text) > HEADLINE_MAX_WORDS else text + "."


# What we buy

def buy_lines(alert: dict, company: Company) -> list[str]:
    """'Renesas, Naka factory, Japan, makes our motor control chip for the mid-drive motor ...; our only
    supplier. The motor control chip takes 26 weeks to reorder.'"""
    lines = []
    lanes = alert["linked_ids"]["lane_ids"]
    for pid in affected_part_ids(alert, company):
        part = company.parts[pid]
        products = [W.PRODUCTS[b.parent_id] for b in company.bom if b.child_id == pid and b.parent_id in company.products]
        if not products:
            parents = [b.parent_id for b in company.bom if b.child_id == pid]
            products = [W.PRODUCTS[b.parent_id] for b in company.bom if b.child_id in parents
                        and b.parent_id in company.products]
        products = list(dict.fromkeys(products))
        maker = f"{supplier_name(part.primary_supplier_id)}, {site_name(part.primary_site_id)}"
        line = f"{W.PARTS[pid].capitalize()}, for the {join_words(products)}, from {maker}"
        if lanes and part.inbound_lane_id in lanes:
            line += f", shipped on the {W.LANES[part.inbound_lane_id]}"
        if part.sole_source:
            line += ": our only supplier."
        else:
            line += (f": a second supplier, {supplier_name(part.alt_supplier_id)}, exists but needs "
                     f"{part.alt_qualification_weeks} weeks before its parts can be used.")
        line += f" Reordering takes {part.lead_time_weeks} weeks."
        lines.append(line)
    return lines


# Cover section

def money_total(report: dict) -> str:
    short = [p for p in report["products"] if p["gap_days"] > 0]
    per_day = sum(p["annual_revenue_chf"] / 365 for p in short)
    gaps = sorted({p["gap_days"] for p in short})
    span = days(gaps[0]) if len(gaps) == 1 else f"{gaps[0]} to {gaps[-1]} days"
    count = NUMBER_WORDS.get(len(short), str(len(short)))
    across = "one product" if len(short) == 1 else f"{count} products"
    return (f"Sales we could lose if nothing is done: {money(report['total_revenue_at_risk_chf'])} across {across} "
            f"({span} short of {money(per_day)} daily sales).")


def depends_sentence(report: dict, company: Company) -> str:
    parts = join_words(list(dict.fromkeys(W.PARTS[p["part_id"]] for p in report["affected_parts"])))
    return f"Sales that depend on the {parts}: {money(report['revenue_exposed_chf'])} a year."


def estimate_lines(alert: dict, others: list[dict]) -> list[str]:
    """Earlier and later estimates of the same story, one line per different stop length."""
    report = report_of(alert)
    current = report.get("outage_days") if report else None
    seen, out = set(), []
    for other in sorted(others, key=lambda a: (a["date"], a["alert_id"])):
        r = report_of(other)
        if not r or r.get("outage_days") is None or r["outage_days"] in seen or r["outage_days"] == current:
            continue
        seen.add(r["outage_days"])
        short = max((p["gap_days"] for p in r["products"]), default=0)
        result = (f"{days(short)} short, {money(r['total_revenue_at_risk_chf'])}" if short
                  else "stock covers it, no sales at risk")
        out.append(f"At the {r['outage_days']}-day estimate of {date_words(other['date'])}: {result}.")
    return out


def last_estimate(alert: dict, others: list[dict]) -> str:
    """The longest stop reported so far in the story, which still stands when a warning has none."""
    earlier = [a for a in others if report_of(a) and (a["date"], a["alert_id"]) < (alert["date"], alert["alert_id"])
               and report_of(a).get("outage_days") is not None]
    if not earlier:
        return ""
    a = max(earlier, key=lambda x: (report_of(x)["outage_days"], x["date"], x["alert_id"]))
    r = report_of(a)
    tail = money(r["total_revenue_at_risk_chf"]) if r["total_revenue_at_risk_chf"] > 0 else "no sales at risk"
    return f"The story's longest estimate so far, {date_words(a['date'])}, {r['outage_days']} days, {tail}, still stands."


def cover_view(alert: dict, others: list[dict], company: Company, outlet: str) -> dict:
    state = cover_state(alert)
    flags = (alert.get("exposure") or {}).get("flags") or []
    view = {"state": state, "flags": [flag_sentence(f) for f in flags],
            "low_confidence": any(f.startswith("Model reports low confidence") for f in flags)}
    report = report_of(alert)
    if state == "none":
        view["box"] = " ".join([s for s in view["flags"] if not s.startswith("The monitor was not confident")]
                               + [last_estimate(alert, others)]).strip()
        return view
    view["bars"] = bar_rows(alert, company)
    view["sentences"] = [cover_sentence(p, report, company, outlet) for p in report["products"]]
    if state == "gap":
        view["total"] = money_total(report)
    else:
        covers = sorted({p["cover_days"] for p in report["products"]})
        span = f"{covers[0]} days" if len(covers) == 1 else f"{covers[0]} to {covers[-1]} days"
        view["total"] = f"Covered: {span} of stock against {stop_phrase(report, company)}. No sales at risk."
    view["depends"] = depends_sentence(report, company)
    view["estimates"] = estimate_lines(alert, others)
    return view


# Options, gaps, sources

def option_label(option: dict, alert: dict, sources: list[dict], company: Company) -> str:
    kind = option["kind"]
    if kind == "other":
        by_n = {s["n"]: s for s in sources}
        first = next((by_n[n] for n in option.get("sources", []) if n in by_n), None)
        return plain_heading(first["heading"]) if first and not first["clause_id"].endswith("preamble") else "Also"
    pids = affected_part_ids(alert, company)
    if kind == "allocation":
        who, makers = _who(alert, company)
        label = W.OPTION_KINDS[kind].format(supplier=who or "the supplier")
        return label.replace("its output", "their output") if len(makers) > 1 else label
    if kind == "alternative_supplier":
        weeks = [company.parts[p].alt_qualification_weeks for p in pids if company.parts[p].alt_qualification_weeks]
        if weeks:
            return W.OPTION_KINDS[kind].format(weeks=min(weeks))
        return "Switch to a second supplier"
    return W.OPTION_KINDS[kind]


def _mentions(gap: str, option: dict, sources: list[dict]) -> bool:
    cited = [s for s in sources if s["clause_id"] in option.get("clause_ids", [])]
    return any(s["clause_id"] in gap or (s["heading"] and s["heading"].lower() in gap.lower()) for s in cited)


def options_view(alert: dict, company: Company) -> tuple[list[dict], list[str]]:
    """Options with labels, plain action text and the clauses they rest on; then the gaps no option
    takes. A gap that names an option's cited clause is shown under that option."""
    note = alert.get("note") or {}
    sources = alert.get("sources") or []
    by_id = {s["clause_id"]: s for s in sources}
    gaps = list(note.get("gaps") or [])
    taken: set[int] = set()
    out = []
    for i, o in enumerate(note.get("options") or [], 1):
        rests = [{"label": source_label(by_id[c], company), "text": plain_text(by_id[c]["text"], company, sources)}
                 for c in o.get("clause_ids", []) if c in by_id]
        own = [j for j, g in enumerate(gaps) if j not in taken and _mentions(g, o, sources)]
        taken.update(own)
        out.append({"n": i, "kind": o["kind"], "label": option_label(o, alert, sources, company),
                    "action": plain_text(o["action"], company, sources), "rests_on": rests,
                    "gaps": [plain_text(gaps[j], company, sources) for j in own]})
    rest = [plain_text(g, company, sources) for j, g in enumerate(gaps) if j not in taken]
    return out, rest


def gaps_view(rest: list[str], first: int = 3) -> dict:
    return {"shown": rest[:first], "more": max(0, len(rest) - first)}


# Story cards and outcome lines

def story_dates(alerts: list[dict]) -> tuple[str, str]:
    ds = sorted(a["date"] for a in alerts)
    return (ds[0], ds[-1]) if ds else ("", "")


def key_alert(alerts: list[dict]) -> dict | None:
    """The earliest alert with the story's peak severity."""
    if not alerts:
        return None
    peak = max(a["triage"]["severity"] or 0 for a in alerts)
    return min((a for a in alerts if (a["triage"]["severity"] or 0) == peak), key=lambda a: (a["date"], a["alert_id"]))


def peak_at_risk(alerts: list[dict]) -> float:
    return max((report_of(a)["total_revenue_at_risk_chf"] for a in alerts if report_of(a)), default=0.0)


def is_lane_story(alerts: list[dict]) -> bool:
    return bool(alerts) and all(a["linked_ids"]["lane_ids"] for a in alerts)


def outcome_line(alerts: list[dict], warning_days: int | None, scenario: dict | None, impact_phrase: str,
                 extra_sea_days: int | None) -> str:
    """The card's outcome line by the plan's rule. Never 'CHF 0'."""
    peak = peak_at_risk(alerts)
    if peak > 0:
        return f"Up to {money(peak)} of sales at risk if nothing is done"
    if warning_days and warning_days > 0 and scenario:
        return (f"Had the stop lasted {scenario['outage_days']} days, {money(scenario['alert_revenue_at_risk_chf'])} "
                "would have been at risk; the early warning left time to act (scenario from the evaluation)")
    if is_lane_story(alerts) and extra_sea_days:
        return (f"Stock absorbed the {extra_sea_days} extra days at sea: no sales at risk, and the team had a "
                "documented decision instead of a scramble")
    return ("Stock lasted longer than the reported stop: no sales at risk, and the team had a documented decision "
            "instead of a scramble")


def flagged_line(first_alert: str, anchor: str, anchor_phrase: str, n_alerts: int, closed: bool) -> str:
    """'flagged the same day the fire started; followed through 19 news updates; now closed'."""
    delta = (date.fromisoformat(first_alert) - date.fromisoformat(anchor)).days
    when = ("the same day" if delta == 0 else f"{days(abs(delta))} after" if delta > 0 else f"{days(-delta)} before")
    tail = "now closed" if closed else "still open"
    updates = "1 news update" if n_alerts == 1 else f"{n_alerts} news updates"
    return f"Flagged {when} {anchor_phrase}; followed through {updates}; {tail}"


def story_status(cases: list[dict]) -> str:
    open_cases = [c for c in cases if c["status"] != "closed"]
    if not open_cases:
        return W.STATUS["closed"]
    stage = max(open_cases, key=lambda c: c["updated"])["stage"]
    return W.STATUS.get(stage, W.STATUS["monitoring"]) if stage in ("impact", "recovery") else W.STATUS["monitoring"]


def story_card(story_id: str, alerts: list[dict], cases: list[dict], anchor_date: str | None,
               warning_days: int | None, scenario: dict | None, extra_sea_days: int | None) -> dict:
    """Card on Home: title, who, dates, the generated 'flagged' line, the outcome line, status, key alert."""
    meta = W.STORIES.get(story_id, W.LIVE_STORY)
    first, last = story_dates(alerts)
    # Open or closed only: a story can close, reopen and close again, so its dates belong on the story page.
    closed = bool(cases) and all(c["status"] == "closed" for c in cases)
    key = key_alert(alerts)
    line = flagged_line(first, anchor_date, meta["anchor"], len(alerts), closed) if anchor_date and first else ""
    return {"story": story_id, "title": meta["title"], "who": meta["who"],
            "dates": f"{date_words(first)} to {date_words(last)}" if first != last else date_words(first),
            "flagged": line, "outcome": outcome_line(alerts, warning_days, scenario, meta.get("impact_phrase", ""),
                                                     extra_sea_days),
            "status": story_status(cases), "key_alert": key["alert_id"] if key else None,
            "number": card_number(alerts, warning_days, anchor_date, meta.get("anchor_on") == "impact"),
            "peak_severity": max((a["triage"]["severity"] or 1 for a in alerts), default=1)}


# v3: show first, explain on click (docs/ux-plan.md section 8)

def _tile(label: str, value: str, hover: str) -> dict:
    return {"label": label, "value": value, "hover": hover}


def _days_span(values: list[int]) -> str:
    values = sorted(set(values))
    return days(values[0]) if len(values) == 1 else f"{values[0]} to {values[-1]} days"


def cover_numbers(alert: dict, company: Company, outlet: str) -> list[dict]:
    """The big numbers above every sentence of a brief, for its stock state.
    gap: Stock, Stop, Days short, Sales at risk. No gap: Stock, Stop or Extra days at sea,
    Shortfall 'none', Sales involved. No report: one tile, Stock 'not computed', with the flags."""
    report = report_of(alert)
    if not report:
        flags = (alert.get("exposure") or {}).get("flags") or []
        return [_tile("Stock", "not computed", " ".join(flag_sentence(f) for f in flags) or
                      "The monitor did not give a stop length.")]
    products = report["products"]
    lane = report.get("outage_days") is None and bool(report.get("lane_ids"))
    sales = _tile("Sales involved", f"{money(report['revenue_exposed_chf'])} a year", depends_sentence(report, company))
    if cover_state(alert) == "gap":
        worst = max(products, key=lambda p: (p["gap_days"], p["revenue_at_risk_chf"]))
        stop = next((a["effective_outage_days"] for a in report["affected_parts"]
                     if a["part_id"] == worst["driving_part_id"]), report.get("outage_days") or 0)
        name = W.PRODUCTS[worst["product_id"]]
        by_product = "; ".join(f"{W.PRODUCTS[p['product_id']]} {p['gap_days']}" for p in products if p["gap_days"] > 0)
        return [_tile("Stock", days(worst["cover_days"]),
                      f"{name[0].upper()}{name[1:]}, the worst hit: {cover_sentence(worst, report, company, outlet)}"),
                _tile("Stop", days(stop), f"The stop is put at {days(stop)}, the monitor's reading of {outlet}."),
                _tile("Days short", days(worst["gap_days"]), f"Days short by product: {by_product}."),
                _tile("Sales at risk", money(report["total_revenue_at_risk_chf"]), money_total(report))]
    covers = [p["cover_days"] for p in products]
    stock = _tile("Stock", _days_span(covers), " ".join(cover_sentence(p, report, company, outlet) for p in products))
    if lane:
        extra = stop_phrase(report, company).replace(" extra days at sea", "")
        middle = _tile("Extra sea days", f"{extra} days", "Ships go round the Cape of Good Hope instead of through "
                       "the Red Sea and Suez.")
    else:
        middle = _tile("Stop", days(report["outage_days"]),
                       f"The stop is put at {days(report['outage_days'])}, the monitor's reading of {outlet}.")
    longer = "the extra days at sea" if lane else "the stop"
    return [stock, middle, _tile("Shortfall", "none", f"Our stock lasts longer than {longer}: no sales at risk."), sales]


def buy_rows(alert: dict, company: Company) -> list[dict]:
    """'What we buy from them' as compact rows: part, maker, source, reorder time."""
    rows = []
    for pid in affected_part_ids(alert, company):
        part = company.parts[pid]
        place = site_name(part.primary_site_id).split(", ")[0].replace(" factories", "").replace(" factory", "")
        source = "only supplier" if part.sole_source else f"{part.alt_qualification_weeks}-week backup"
        row = {"part": W.PARTS[pid], "maker": f"{supplier_name(part.primary_supplier_id)} ({place})",
               "source": source, "reorder": f"{part.lead_time_weeks}-week reorder"}
        if word_count(" ".join(row.values())) > BUY_ROW_MAX_WORDS:  # a long supplier name: drop the place
            row["maker"] = supplier_name(part.primary_supplier_id)
        rows.append(row)
    return rows


BUY_ROW_MAX_WORDS = 12
OPTION_SHORT = {
    "allocation": "Ask {supplier} for our share",
    "alternative_supplier": "Switch to the second supplier",
    "safety_stock": "Hold more stock",
    "demand": "Decide which products come first",
}
OPTION_MAX_WORDS, LINE_MAX_WORDS = 8, 25


def first_sentence(text: str, max_words: int = LINE_MAX_WORDS) -> str:
    m = re.match(r"(.+?[.!?])(\s|$)", text.strip())
    return _cut(m.group(1) if m else text.strip(), max_words)


def source_short(source: dict, company: Company) -> str:
    """'Our contract with Renesas, clause 1': the source without the clause heading."""
    name = doc_name(source["doc_id"], company)
    cid = source["clause_id"]
    return f"{name}, {W.INTRODUCTION}" if cid.endswith("-preamble") else f"{name}, clause {cid.split(':')[-1].rsplit('-', 1)[-1]}"


def option_cards(alert: dict, company: Company) -> list[dict]:
    """Option cards: a verb headline of at most eight words, one line of at most 25 words, the sources
    named without quotes, the gap line; the full action and quotes stay in 'action' and 'rests_on'."""
    options, _ = options_view(alert, company)
    by_id = {s["clause_id"]: s for s in alert.get("sources") or []}
    raw = (alert.get("note") or {}).get("options") or []
    cards = []
    for o, r in zip(options, raw, strict=True):
        if o["kind"] in OPTION_SHORT:
            who, makers = _who(alert, company)
            head = OPTION_SHORT[o["kind"]].format(supplier=who if len(makers) == 1 else "our suppliers")
        else:
            head = o["label"]
        names = list(dict.fromkeys(source_short(by_id[c], company) for c in r.get("clause_ids", []) if c in by_id))
        cards.append({**o, "headline": _cut(head, OPTION_MAX_WORDS), "line": first_sentence(o["action"]),
                      "sources_short": names, "gap_line": first_sentence(o["gaps"][0]) if o["gaps"] else ""})
    return cards


def brief_preview(view: dict, cards: list[dict], numbers: list[dict]) -> dict:
    """What Home and Story show of a brief: headline, the big numbers, the first option's headline."""
    return {"headline": view["headline"], "numbers": numbers,
            "first_option": cards[0]["headline"] if cards else ""}


def card_number(alerts: list[dict], warning_days: int | None, anchor_date: str | None, slow: bool = False) -> dict:
    """The one big number of a story card with a label of at most three words: money at risk when a
    warning saw a shortfall; for a slow shock, days of warning before the official impact; otherwise
    the days from the event (or the official date) to the first warning."""
    peak = peak_at_risk(alerts)
    if peak > 0:
        return {"value": money(peak), "label": "at risk"}
    if slow and warning_days and warning_days > 0:
        return {"value": days(warning_days), "label": "of warning"}
    first, _ = story_dates(alerts)
    if not first or not anchor_date:  # no event date (a live story): no number rather than a guess
        return {}
    delta = (date.fromisoformat(first) - date.fromisoformat(anchor_date)).days
    if delta <= 0:
        return {"value": "same-day", "label": "warning"}
    return {"value": days(delta), "label": "to warn"}


# Story page helpers

def count_line(n_read: int, n_warnings: int, n_quiet: int, n_lookalikes: int) -> str:
    """'Read 25 stories about this period, raised 19 warnings, kept 6 quiet (of which 3 look-alikes it
    did not fall for).'"""
    tail = f" (of which {n_lookalikes} look-alikes it did not fall for)" if n_lookalikes else ""
    stories = "1 story" if n_read == 1 else f"{n_read} stories"
    warnings = "1 warning" if n_warnings == 1 else f"{n_warnings} warnings"
    return f"Read {stories} about this period, raised {warnings}, kept {n_quiet} quiet{tail}."


def longest_so_far(alerts: list[dict]) -> list[dict]:
    """A step per warning date: the longest stop reported so far and its sales at risk, so the money
    on the timeline does not flip between consecutive warnings."""
    best: dict | None = None
    steps = []
    for a in sorted(alerts, key=lambda a: (a["date"], a["alert_id"])):
        r = report_of(a)
        if r and r.get("outage_days") is not None and (best is None or r["outage_days"] > best["days"]):
            best = {"days": r["outage_days"], "at_risk": r["total_revenue_at_risk_chf"]}
        if best and (not steps or steps[-1]["days"] != best["days"]):
            steps.append({"date": a["date"], **best})
    return steps


def turning_points(alerts: list[dict]) -> list[str]:
    """Alert IDs whose stop length, severity, stage or product set differs from the warning before."""
    out, prev = [], None
    for a in sorted(alerts, key=lambda a: (a["date"], a["alert_id"])):
        r = report_of(a) or {}
        key = (r.get("outage_days"), a["triage"]["severity"], a["triage"]["signal_stage"],
               tuple(sorted(p["product_id"] for p in r.get("products", []) if p["gap_days"] > 0)))
        if prev is None or key != prev:
            out.append(a["alert_id"])
        prev = key
    return out


# Quiet items

QUIET_GROUPS = [
    ("lookalike", "Look-alikes it did not fall for"),
    ("not_ours", "Not about our suppliers"),
    ("mentions", "Mentions a supplier of ours, but nothing is disrupted"),
    ("minor", "About a supplier of ours: minor, inside our stock"),
    ("recovery", "Recovery news that closed a story"),
]


def quiet_group(row: dict, lookalike: bool) -> str:
    """Group of an item that raised no warning, from its item log row."""
    if row.get("closed_cases"):
        return "recovery"
    if not row["is_relevant"]:
        if lookalike:
            return "lookalike"
        return "mentions" if row["linked_ids"] else "not_ours"
    return "minor"


def quiet_reason(rationale: str, company: Company) -> str:
    """The monitor's own one-line reason, codes replaced by names."""
    return plain_text(rationale, company)


# Timeline

def timeline_layout(points: list[dict], width: int = 900, step: int = 14, pad: int = 40) -> dict:
    """Positions for the story timeline. points: [{'date', 'kind', ...}]. x advances by min(days, step)
    units between distinct dates, so long quiet spells do not stretch the axis; a gap longer than
    `step` days is marked for a dashed segment with its length in words. Items of one day stack."""
    if not points:
        return {"points": [], "gaps": [], "width": width}
    dates = sorted({p["date"] for p in points})
    units, gaps = [0], []
    for a, b in zip(dates, dates[1:]):
        d = (date.fromisoformat(b) - date.fromisoformat(a)).days
        units.append(units[-1] + min(d, step))
        if d > step:
            gaps.append({"from": a, "to": b, "days": d, "label": gap_words(d)})
    span = max(units[-1], 1)
    scale = (width - 2 * pad) / span
    x_of = {d: pad + u * scale for d, u in zip(dates, units)}
    stack: dict[str, int] = {}
    out = []
    for p in sorted(points, key=lambda p: (p["date"], p.get("order", 0))):
        level = stack.get(p["date"], 0)
        stack[p["date"]] = level + 1
        out.append({**p, "x": round(x_of[p["date"]], 1), "level": level})
    for g in gaps:
        g["x1"], g["x2"] = round(x_of[g["from"]], 1), round(x_of[g["to"]], 1)
    return {"points": out, "gaps": gaps, "width": width, "x_of": {d: round(x, 1) for d, x in x_of.items()}}


def gap_words(n_days: int) -> str:
    if n_days >= 60:
        months = round(n_days / 30.4)
        return f"{months} months"
    if n_days >= 14:
        return f"{round(n_days / 7)} weeks"
    return days(n_days)


def _esc(s: str) -> str:
    return html.escape(s, quote=True)


def timeline_svg(layout: dict, official: str | None = None, official_title: str = "", end_label: str = "",
                 height: int = 170) -> str:
    """Inline SVG: hollow grey dots for news kept quiet, filled dots by severity for warnings, a
    dashed vertical line on the official impact date, a hollow red ring for a warning without a
    stock estimate. Hover text through <title>; no links inside."""
    w = layout["width"]
    base = height - 40
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {height}" width="100%" role="img" '
             f'aria-label="Timeline of the story">']
    xs = sorted(layout.get("x_of", {}).items())
    segs = [(a, b) for a, b in zip(xs, xs[1:])]
    long_gaps = {(g["from"], g["to"]) for g in layout["gaps"]}
    for (da, xa), (db, xb) in segs:
        dash = ' stroke-dasharray="4 4"' if (da, db) in long_gaps else ""
        parts.append(f'<line x1="{xa}" y1="{base}" x2="{xb}" y2="{base}" stroke="#9AA7B4" stroke-width="2"{dash}/>')
    for g in layout["gaps"]:
        mid = (g["x1"] + g["x2"]) / 2
        parts.append(f'<text x="{mid}" y="{base + 18}" font-size="11" fill="#6B7785" text-anchor="middle">'
                     f'{_esc(g["label"])}</text>')
    if official and official in layout.get("x_of", {}):
        x = layout["x_of"][official]
        parts.append(f'<line x1="{x}" y1="10" x2="{x}" y2="{base + 6}" stroke="#1B2633" stroke-width="1.5" '
                     f'stroke-dasharray="5 4"><title>{_esc(official_title)}</title></line>')
    for p in layout["points"]:
        y = base - 14 - p["level"] * 14
        title = _esc(p.get("title", ""))
        if p["kind"] == "warning":
            colour = W.SEVERITY_COLOUR.get(p.get("severity") or 3, "#D9901A")
            if p.get("no_estimate"):
                parts.append(f'<circle cx="{p["x"]}" cy="{y}" r="6" fill="#FFFFFF" stroke="#C2402D" '
                             f'stroke-width="2.5"><title>{title}</title></circle>')
            else:
                parts.append(f'<circle cx="{p["x"]}" cy="{y}" r="6" fill="{colour}"><title>{title}</title></circle>')
        else:
            parts.append(f'<circle cx="{p["x"]}" cy="{y}" r="5" fill="#FFFFFF" stroke="#9AA7B4" stroke-width="1.5">'
                         f'<title>{title}</title></circle>')
    if xs:
        parts.append(f'<text x="{xs[0][1]}" y="{height - 4}" font-size="11" fill="#6B7785">'
                     f'{_esc(date_words(xs[0][0]))}</text>')
        parts.append(f'<text x="{xs[-1][1]}" y="{height - 4}" font-size="11" fill="#6B7785" text-anchor="end">'
                     f'{_esc(date_words(xs[-1][0]) + (" " + end_label if end_label else ""))}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _axis_dates(start: date, horizon: int) -> list[tuple[int, str]]:
    """(day, 'Apr') for the first of each month inside the axis, after the start date."""
    out, d = [], date(start.year + (start.month == 12), start.month % 12 + 1, 1)
    while (d - start).days <= horizon:
        out.append(((d - start).days, d.strftime("%b")))
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return out


def bars_svg(rows: list[dict], width: int = 760, row_h: int = 46, start: str | None = None,
             today: str | None = None, stop_word: str = "stop") -> str:
    """One bar per product: stock segments (part, boards, finished goods) on a day axis from the
    story's start, the stop drawn as a line over it, the shortfall in red. With `start` (the story's
    open date) the axis is in dates, and `today` (the warning date) is marked on it."""
    if not rows:
        return ""
    d0 = date.fromisoformat(start) if start else None
    now = (date.fromisoformat(today) - d0).days if d0 and today else None
    horizon = max(max(max(r["cover_days"], r["stop_days"]) for r in rows), now or 0) or 1
    left, right = min(260, max(150, 16 + 7 * max(len(r["product"]) for r in rows))), 24
    scale = (width - left - right) / horizon
    shades = ["#2E7D6B", "#5FA595", "#9CCBBF", "#C9E3DC"]
    top = 22 if now is not None else 10
    h = top + len(rows) * row_h + 24 + (14 if d0 else 0)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {h}" width="100%" role="img" '
           f'aria-label="Days of stock against the {_esc(stop_word)}">']
    for i, r in enumerate(rows):
        y = top + i * row_h
        out.append(f'<text x="0" y="{y + 17}" font-size="13" fill="#1B2633">{_esc(r["product"])}</text>')
        x = left
        for j, (label, d) in enumerate(r["segments"]):
            w = d * scale
            out.append(f'<rect x="{x:.1f}" y="{y + 4}" width="{w:.1f}" height="18" fill="{shades[j % 4]}">'
                       f'<title>{_esc(f"{d} days of {label}")}</title></rect>')
            x += w
        if r["gap_days"] > 0:
            out.append(f'<rect x="{x:.1f}" y="{y + 4}" width="{r["gap_days"] * scale:.1f}" height="18" '
                       f'fill="#F3D3CD" stroke="#C2402D" stroke-dasharray="3 2"><title>'
                       f'{_esc(days(r["gap_days"]) + " short")}</title></rect>')
        sx = left + r["stop_days"] * scale
        ends = f"{stop_word} ends {date_words(date.fromordinal(d0.toordinal() + r['stop_days']))}" if d0 else ""
        out.append(f'<line x1="{sx:.1f}" y1="{y}" x2="{sx:.1f}" y2="{y + 26}" stroke="#1B2633" stroke-width="2">'
                   + (f'<title>{_esc(ends)}</title>' if ends else "") + '</line>')
        out.append(f'<text x="{left}" y="{y + 38}" font-size="11" fill="#6B7785">stock {r["cover_days"]} days, '
                   f'{_esc(stop_word)} {r["stop_days"]} days</text>')
    if d0 is None:
        out.append(f'<text x="{left}" y="{h - 4}" font-size="11" fill="#6B7785">day 0</text>')
        out.append(f'<text x="{width - right}" y="{h - 4}" font-size="11" fill="#6B7785" text-anchor="end">'
                   f'day {horizon}</text></svg>')
        return "".join(out)
    axis = top + len(rows) * row_h + 4
    out.append(f'<line x1="{left}" y1="{axis}" x2="{width - right}" y2="{axis}" stroke="#9AA7B4" stroke-width="1"/>')
    first, last = date_words(d0), date_words(date.fromordinal(d0.toordinal() + horizon))
    for day, month in _axis_dates(d0, horizon):
        x = left + day * scale
        out.append(f'<line x1="{x:.1f}" y1="{axis}" x2="{x:.1f}" y2="{axis + 4}" stroke="#9AA7B4" stroke-width="1"/>')
        if x - left > 7 * len(first) + 12 and width - right - x > 7 * len(last) + 12:
            out.append(f'<text x="{x:.1f}" y="{axis + 16}" font-size="11" fill="#6B7785" text-anchor="middle">'
                       f'{month}</text>')
    out.append(f'<text x="{left}" y="{axis + 16}" font-size="11" fill="#6B7785">{first}</text>')
    out.append(f'<text x="{width - right}" y="{axis + 16}" font-size="11" fill="#6B7785" text-anchor="end">'
               f'{last}</text>')
    if now is not None:
        tx = left + now * scale
        label = f"today, {date_words(today).rsplit(' ', 1)[0]}"
        anchor = "start" if now * scale < 60 else "end" if width - right - tx < 60 else "middle"
        # Drawn first, so the bars and their labels sit on top of the marker.
        out.insert(1, f'<line x1="{tx:.1f}" y1="{top - 6}" x2="{tx:.1f}" y2="{axis}" stroke="#2B6CB0" '
                      f'stroke-width="1.5" stroke-dasharray="4 3"><title>{_esc(label)}</title></line>')
        out.append(f'<text x="{tx:.1f}" y="{top - 9}" font-size="11" fill="#2B6CB0" text-anchor="{anchor}">'
                   f'{_esc(label)}</text>')
    out.append("</svg>")
    return "".join(out)


# The whole brief

def brief_view(alert: dict, item: dict, others: list[dict], company: Company) -> dict:
    """Everything a brief shows, in order, as plain data for the page to render."""
    note = alert.get("note") or {}
    options, rest = options_view(alert, company)
    sources = alert.get("sources") or []
    cited = {c for o in note.get("options") or [] for c in o.get("clause_ids", [])}
    exposure = alert.get("exposure") or {}
    request = exposure.get("request") or {}
    return {
        "headline": headline(alert, item, company),
        "news": {"headline": item.get("headline", ""), "outlet": item.get("source", ""), "url": item.get("url", ""),
                 "date": date_words(item.get("date") or alert["date"])},
        "what_happened": item.get("summary", ""),
        "buy": buy_lines(alert, company),
        "cover": cover_view(alert, others, company, item.get("source", "the news")),
        "options": options,
        "gaps": gaps_view(rest),
        "numbers": cover_numbers(alert, company, item.get("source", "the news")),
        "buy_rows": buy_rows(alert, company),
        "cards": option_cards(alert, company),
        "cost": f"This warning cost {usd(alert.get('cost_usd', 0.0))} in model calls.",
        "why": {"rationale": alert["triage"].get("rationale", ""),
                "confidence": W.CONFIDENCE.get(alert["triage"].get("confidence"), ""),
                "exposure_reasoning": request.get("rationale", ""),
                "found": len(sources), "cited": len([s for s in sources if s["clause_id"] in cited]),
                "clauses": [{"label": source_label(s, company), "cited": s["clause_id"] in cited,
                             "old": bool(s.get("superseded"))} for s in sources]},
    }


def surface_text(view: dict) -> str:
    """Every string a brief shows outside its collapsed sections ('why' and the trace), for the
    no-code and plain-words tests."""
    out: list[str] = []

    def walk(x) -> None:
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list | tuple):
            for v in x:
                walk(v)

    walk({k: v for k, v in view.items() if k not in ("why", "news")})
    walk(view["news"]["headline"])
    return "\n".join(out)
