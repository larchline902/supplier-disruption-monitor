"""Tests for the brief renderer (app/render.py) and the Brief page (app/views/brief.py): the pure
helpers against the committed runs and evaluation files, and an offline run of the page through
streamlit.testing (no key, no network). Decisions go to a scratch file via SDM_DECISIONS_PATH."""
import json
import re
import sys
from datetime import date

import pytest

from sdm import brief, inbox
from sdm.company import default_company
from sdm.inbox import Decision
from sdm.paths import ROOT

APP = ROOT / "app"
sys.path.insert(0, str(APP))

import render  # noqa: E402

CODE = brief.CODE_RE
BANNED = re.compile(r"\b(fabs?|sites?|alerts?|outages?|triage|exposure|cover)\b", re.IGNORECASE)
COMPANY = default_company()
STORIES = {s["story"]: s for s in inbox.story_index()}
CORPUS = inbox.corpus_items()
WARNINGS = [(s, a) for s in STORIES.values() for a in s["alerts"]]


def alert(story: str, alert_id: str) -> dict:
    return next(a for a in STORIES[story]["alerts"] if a["alert_id"] == alert_id)


def view(s: dict, a: dict) -> dict:
    return brief.brief_view(a, CORPUS[a["item_id"]], s["alerts"], COMPANY)


def decision(**kw) -> Decision:
    base = {"run": "data/runs/dev", "alert_id": "ALERT-0014", "item_id": "D1-014", "action": "approve",
            "reviewer": "Etienne", "decided_at": "2026-12-09T10:00:00+00:00"}
    return Decision(**{**base, **kw})


# Fixed sentences the app writes

LABELS = (render.H_WHAT, render.H_BUY, render.H_STOCK, render.H_STOCK_LANE, render.H_TODO, render.H_OPEN,
          render.H_DECISION)


def test_fixed_sentences_are_plain():
    for text in (render.DRAFTS, render.NO_NAME, render.NO_OPTION, render.NO_OPTIONS, render.NO_GAPS,
                 render.WHY_CAPTION, render.PURCHASING, render.H_ADD_UP, *LABELS):
        assert not CODE.search(text) and not BANNED.search(text), text
        assert "\u2014" not in text and "!" not in text
    assert render.DRAFTS == "It drafts, a person approves: nothing is sent or ordered by this system."


def test_section_labels_are_at_most_three_words():
    for label in LABELS:
        assert len(label.split()) <= 3, label


# Trace

def test_step_rows_name_the_three_steps_with_their_limits():
    rows = render.step_rows(alert("D1", "ALERT-0014"))
    assert [r["step"] for r in rows] == ["first read", "lookups", "draft"]
    assert [r["form"] for r in rows] == ["Triage", "ExposureRequest", "MitigationNote"]
    assert [r["requests"].rsplit(" ", 1)[1] for r in rows] == ["3", "8", "3"]
    assert rows[1]["requests"] == "requests 3 of 8"
    assert rows[0]["tokens"] == "5,505 in, 673 out" and rows[0]["latency"].endswith(" s")
    assert rows[2]["model"] == "claude-sonnet-5-5"


@pytest.mark.parametrize("s,a", WARNINGS, ids=[f"{s['story']}-{a['alert_id']}" for s, a in WARNINGS])
def test_every_warning_has_its_steps_inside_the_budget(s, a):
    rows = render.step_rows(a)
    assert rows[0]["step"] == "first read" and rows[-1]["step"] == "draft"
    for r, call in zip(rows, a["model_calls"]):
        used, limit = r["requests"].removeprefix("requests ").split(" of ")
        assert int(used) == call["usage"]["requests"] <= int(limit)


def test_step_rows_without_calls():
    assert render.step_rows({"model_calls": []}) == [] and render.step_rows({}) == []


def test_eval_lines_are_read_from_the_files():
    dev = json.loads((inbox.RESULTS_DIR / "dev_v2.json").read_text())
    test = json.loads((inbox.RESULTS_DIR / "test_final.json").read_text())
    lines = render.eval_lines(dev, test)
    cit = dev["full"]["citations"]
    assert lines["citations"] == (f"Every citation points at a clause that exists; checked by code, "
                                  f"{cit['citations_resolved']} of {cit['citations']} on dev.")
    assert "112 of 112" in lines["citations"]
    assert lines["footer"] == "0 budget trips and 0 answer-form failures on dev and test."
    dev["full"]["budget_trips"], test["full"]["metrics"]["flagged"] = 2, ["x"]
    assert render.eval_lines(dev, test)["footer"] == "2 budget trips and 1 answer-form failures on dev and test."


# Decision helpers

def test_due_default_is_two_days_after_the_warning():
    assert render.due_default("2021-03-30") == date(2021, 4, 1)
    assert render.due_default("2021-12-31") == date(2022, 1, 2)


def test_option_words():
    assert render.option_words([1]) == "option 1"
    assert render.option_words([1, 2]) == "options 1 and 2"
    assert render.option_words([1, 2, 3]) == "options 1, 2 and 3"
    assert render.option_words([]) == "no option"


def test_banner_text_for_each_action():
    a = decision(options=[1, 2], owner="Purchasing", due="2021-04-01")
    assert render.banner_text(a) == "Approved by Etienne on 9 Dec: options 1 and 2, owner Purchasing, due 1 Apr 2021."
    e = decision(action="edit", edited_note="x", options=[3], owner="Logistics", due="2021-04-02", comment="ok ")
    assert render.banner_text(e) == ('Edited and approved by Etienne on 9 Dec: option 3, owner Logistics, '
                                     'due 2 Apr 2021. Comment: "ok"')
    r = decision(action="reject", options=[1], owner="Purchasing")
    assert render.banner_text(r) == "Rejected by Etienne on 9 Dec."
    old = decision(options=None, owner=None, due=None)  # a decision written before options existed
    assert render.banner_text(old) == "Approved by Etienne on 9 Dec."


def test_flash_and_supplier_words():
    assert render.flash_text("Mia", date(2026, 12, 9), "Renesas") == (
        "Recorded for Mia on 9 Dec 2026. Nothing was sent to Renesas or anyone else.")
    assert render.supplier_words(alert("D1", "ALERT-0014"), COMPANY) == "Renesas"
    assert render.supplier_words(alert("D3", "ALERT-0001"), COMPANY) == "NXP and Infineon"
    none = {"linked_ids": {"supplier_ids": [], "site_ids": [], "lane_ids": ["L1"]}}
    assert render.supplier_words(none, COMPANY) == "any supplier"
    by_site = {"linked_ids": {"supplier_ids": [], "site_ids": ["SS01"], "lane_ids": []}}
    assert render.supplier_words(by_site, COMPANY) == "Renesas"


def test_merge_choices():
    d1, d2 = date(2021, 4, 1), date(2021, 3, 31)
    choices = [{"n": 1, "do": True, "owner": "Purchasing", "due": d1},
               {"n": 2, "do": False, "owner": "Sales", "due": d2},
               {"n": 3, "do": True, "owner": " ", "due": d1}]
    assert render.merge_choices(choices) == ([1, 3], "Purchasing", "2021-04-01")
    choices[1]["do"] = True
    assert render.merge_choices(choices) == ([1, 2, 3], "Purchasing and Sales", "2021-03-31")
    assert render.merge_choices([{"n": 1, "do": False, "owner": "x", "due": d1}]) == ([], None, None)


# v3 short lines

def test_news_tail_drops_the_date_when_it_is_the_warning_date():
    news = {"outlet": "Reuters via Malay Mail", "date": "30 Mar 2021"}
    assert render.news_tail(news, "30 Mar 2021") == "Reuters via Malay Mail"
    assert render.news_tail(news, "31 Mar 2021") == "Reuters via Malay Mail, 30 Mar 2021"
    assert render.news_tail({"outlet": "", "date": ""}, "30 Mar 2021") == "the news"
    assert render.news_tail({}, "30 Mar 2021") == "the news"


def test_rests_line_merges_clauses_of_one_document():
    fire = "Our playbook for a fire or accident at a supplier"
    assert render.rests_line([f"{fire}, clause 3", f"{fire}, clause 1"]) == f"rests on: {fire}, clauses 3 and 1"
    assert render.rests_line([f"{fire}, clause 8", "Our contract with Renesas, clause 1"]) == (
        f"rests on: {fire}, clause 8; Our contract with Renesas, clause 1")
    assert render.rests_line(["Our contract with Renesas, introduction"]) == (
        "rests on: Our contract with Renesas, introduction")
    assert render.rests_line([]) == ""


def test_clause_label_counts_the_clauses():
    assert render.clause_label({"rests_on": [{}]}) == "See the clause"
    assert render.clause_label({"rests_on": [{}, {}]}) == "See the clauses"
    assert render.clause_label({"rests_on": []}) == "Full text" == render.clause_label({})


def test_option_more_gaps_keeps_what_the_amber_line_does_not_show():
    assert render.option_more_gaps({"gaps": [], "gap_line": ""}) == [] == render.option_more_gaps({})
    assert render.option_more_gaps({"gaps": ["A."], "gap_line": "A."}) == []
    assert render.option_more_gaps({"gaps": ["A.", "B."], "gap_line": "A."}) == ["B."]
    long = "A long gap. With a second sentence."
    assert render.option_more_gaps({"gaps": [long], "gap_line": "A long gap."}) == [long]


def test_gap_split_shows_one_line_and_folds_the_rest():
    assert render.gap_split([]) == {"first": "", "more": [], "label": ""}
    assert render.gap_split(["Only one."]) == {"first": "Only one.", "more": [], "label": ""}
    g = render.gap_split(["One.", "Two.", "Three."])
    assert g == {"first": "One.", "more": ["Two.", "Three."], "label": "and 2 more the documents do not say"}
    cut = render.gap_split(["First sentence. Second sentence."])
    assert cut == {"first": "First sentence.", "more": ["First sentence. Second sentence."], "label": "Read in full"}


def test_gap_split_prefers_a_plain_gap_and_keeps_every_gap():
    rest = ["The outage_days field is missing.", "The alert names no site.", "Stock levels are not given."]
    g = render.gap_split(rest)
    assert g["first"] == "Stock levels are not given."
    assert g["more"] == rest[:2] and g["label"] == "and 2 more the documents do not say"
    # None reads plainly: the first gap stays the line.
    assert render.gap_split(rest[:2])["first"] == rest[0]
    # Look-alikes of the avoided words do not count.
    assert render.gap_split(["Websites and covered costs.", "x"])["first"] == "Websites and covered costs."


@pytest.mark.parametrize("s,a", WARNINGS, ids=[f"{s['story']}-{a['alert_id']}" for s, a in WARNINGS])
def test_short_lines_have_no_codes(s, a):
    v = view(s, a)
    rest = brief.options_view(a, COMPANY)[1]
    g = render.gap_split(rest)
    assert len(g["more"]) >= len(rest) - 1  # nothing is dropped
    lines = [g["first"], g["label"], *(render.rests_line(c["sources_short"]) for c in v["cards"]),
             *(" ".join(render.buy_cells(r)) for r in v["buy_rows"]), render.news_tail(v["news"], v["headline"]["date"])]
    for line in lines:
        assert not CODE.search(line), line
    for c in v["cards"]:
        assert len(c["headline"].split()) <= 8


def test_box_extra_keeps_only_what_the_tile_does_not_show():
    cover = brief.cover_view(alert("D1", "ALERT-0008"), STORIES["D1"]["alerts"], COMPANY, "TrendForce")
    assert render.box_extra(cover) == "The story's longest estimate so far, 22 Mar 2021, 90 days, CHF 6.2m, still stands."
    only_flags = {"box": "It could not tell which supplier.", "flags": ["It could not tell which supplier."]}
    assert render.box_extra(only_flags) == ""
    assert render.box_extra({}) == ""


def test_buy_cells():
    row = {"part": "motor control chip", "maker": "Renesas (Naka)", "source": "only supplier",
           "reorder": "26-week reorder"}
    assert render.buy_cells(row) == ["Motor control chip", "Renesas (Naka)", "only supplier", "26-week reorder"]
    assert render.buy_cells({**row, "part": ""})[0] == ""


def test_choices_of_gives_every_option_the_one_owner_and_due_date():
    d = date(2021, 4, 1)
    choices = render.choices_of({1: True, 2: False}, "Purchasing", d)
    assert choices == [{"n": 1, "do": True, "owner": "Purchasing", "due": d},
                       {"n": 2, "do": False, "owner": "Purchasing", "due": d}]
    assert render.merge_choices(choices) == ([1], "Purchasing", "2021-04-01")
    assert render.choices_of({}, "x", d) == []


# Plain text

def test_reason_text_drops_doubled_names_and_replaces_codes():
    text = "our supplier S01 Renesas Electronics and its site SS01 Naka Factory (SS01), part PT01, P1 TD-M90, P2 and L1"
    out = render.reason_text(text, COMPANY)
    assert not CODE.search(out)
    assert "Renesas Renesas" not in out and "Naka factory, Japan Naka" not in out and "(TD-M90) TD-M90" not in out
    assert "Renesas Electronics" in out and "Naka Factory" in out and "motor control chip" in out
    assert "cargo hub motor (TD-H45)" in out and "sea route China to Rotterdam" in out
    # A code followed by a word that is not its own name is replaced, not dropped.
    assert render.reason_text("P1 motor", COMPANY) == "mid-drive motor (TD-M90) motor"
    assert render.reason_text("", COMPANY) == ""


@pytest.mark.parametrize("s,a", WARNINGS, ids=[f"{s['story']}-{a['alert_id']}" for s, a in WARNINGS])
def test_edit_text_has_no_codes_and_every_option(s, a):
    v = view(s, a)
    text = render.note_plain(v, a, COMPANY)
    assert not CODE.search(text), text
    assert "[1]" not in text
    for o in v["options"]:
        assert f"{o['n']}. {o['label']}: " in text
    gaps = (a.get("note") or {}).get("gaps") or []
    assert ("What the documents do not say:" in text) == bool(gaps)
    assert text.count("\n- ") == len(gaps)


@pytest.mark.parametrize("s,a", WARNINGS, ids=[f"{s['story']}-{a['alert_id']}" for s, a in WARNINGS])
def test_why_text_has_no_codes(s, a):
    w = view(s, a)["why"]
    for text in (w["rationale"], w["exposure_reasoning"]):
        assert not CODE.search(render.reason_text(text, COMPANY))


def test_case_of_finds_the_open_date():
    s = STORIES["D1"]
    assert render.case_of(s, alert("D1", "ALERT-0014"))["opened"] == "2021-03-19"
    assert render.case_of({"cases": []}, alert("D1", "ALERT-0014")) is None


# The page, offline

def _app(monkeypatch, tmp_path, **params):
    from streamlit.testing.v1 import AppTest

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("SDM_DECISIONS_PATH", str(tmp_path / "decisions.jsonl"))
    at = AppTest.from_file(str(APP / "app.py"), default_timeout=60)
    for k, v in params.items():
        at.query_params[k] = v
    at.switch_page("views/brief.py")
    return at.run()


def _markup(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def _visible(at) -> str:
    """Markdown outside every expander (the collapsed sections), with the CSS left out."""
    inside = {id(m) for e in at.expander for m in e.markdown}
    return "\n".join(m.value for m in at.markdown if id(m) not in inside and "<style>" not in m.value)


def _expander(at, label: str):
    return next(e for e in at.expander if e.label == label)


WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’.,%-]*")


def _visible_words(at) -> int:
    """Words a reader sees on load, as the capture script counts them: markdown outside the expanders
    (tags and SVG hover titles dropped), the expander labels and the form's labels."""
    text = re.sub(r"<title>.*?</title>", " ", _visible(at), flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    labels = [w.label for kind in (at.expander, at.checkbox, at.text_input, at.date_input, at.button) for w in kind]
    return len(WORD.findall(" ".join([text, *labels])))


def test_brief_page_renders_the_renesas_brief(monkeypatch, tmp_path):
    at = _app(monkeypatch, tmp_path, story="D1", alert="ALERT-0014")
    assert not at.exception
    text = _markup(at)
    assert 'data-sdm-screen="brief"' in text and 'data-sdm-alert="ALERT-0014"' in text
    visible = _visible(at)
    # The stranger test: a fire at a chip supplier, 45 days short, CHF 19.6m, ask for our allocation
    # under the contract, a person approves; all on the surface.
    for part in ("Fire at Renesas, our only source for the motor control chip.", "critical", "30 Mar 2021",
                 "Japan asks Taiwan manufacturers", "Reuters via Malay Mail", "75 days", "120 days", "45 days",
                 "Days short", "CHF 19.6m", "Sales at risk", render.H_BUY, "Motor control chip", "only supplier",
                 "26-week reorder", render.H_STOCK, "today, 30 Mar", render.H_TODO, "1.</span>Ask Renesas for our share",
                 "allocation under the contract", ("rests on: Our playbook for a fire or accident at a supplier, clause 8; "
                  "Our contract with Renesas, clause 1"), "clauses 3 and 1", render.H_OPEN, render.H_DECISION,
                 render.DRAFTS, "This warning cost USD 0.016 in model calls."):
        assert part in visible, part
    # One click deeper: the summary, the sentences behind the numbers, the quotes, the other gaps.
    labels = [e.label for e in at.expander]
    assert labels == ["What happened", "How the numbers add up", "See the clauses", "See the clauses",
                      "See the clause", "and 5 more the documents do not say", "Why it thinks so", "Trace"]
    plain = re.sub(r"<[^>]+>", " ", visible)  # hover titles live inside the tags
    for part in ("Kajiyama", "CHF 162m a year", "45 days short: CHF 11.8m", "100-day estimate"):
        assert part not in plain and part in text, part
    add_up = "\n".join(m.value for m in _expander(at, "How the numbers add up").markdown)
    assert "At the 100-day estimate of 31 Mar 2021: 25 days short, CHF 10.7m." in add_up
    assert "Sales we could lose if nothing is done: CHF 19.6m" in add_up
    clause = "\n".join(m.value for m in at.expander[2].markdown)
    assert "Our contract with Renesas, clause 1: Scope: part and factory" in clause and "sdm-b-quote" in clause
    assert "quote the clause ID in the draft. The scope clause" in clause  # the full action text
    assert _visible_words(at) + 15 <= 500  # 15: the header links and "Back to the story"
    assert not CODE.search(plain), CODE.search(plain)
    page = "\n".join(m.value for m in at.markdown if "data-sdm-screen" not in m.value)
    assert not CODE.search(re.sub(r'href="[^"]*"', "", page))  # the IDs live only in the Trace's code blocks
    trace_x = _expander(at, "Trace")
    trace = "\n".join(m.value for m in trace_x.markdown)
    codes = "\n".join(c.value for c in trace_x.code)
    assert "requests 3 of 8" in trace and "MitigationNote" in trace and not CODE.search(trace)
    assert "warning ALERT-0014, news item D1-014, case CASE-001, run data/runs/dev, linked S01, SS01" in codes
    assert "get_exposure" in codes and len(trace_x.code) == len(alert("D1", "ALERT-0014")["tool_calls"]) + 1
    assert "0 budget trips and 0 answer-form failures on dev and test." in trace
    assert "112 of 112 on dev" in "\n".join(m.value for m in _expander(at, "Why it thinks so").markdown)
    assert [b.label for b in at.button] == ["Approve selected", "Edit and approve", "Reject"]
    assert [c.label for c in at.checkbox] == ["1. Ask Renesas for our share", "2. Confirm the event: damage",
                                              "3. Scope: part and factory"]
    assert [w.label for w in at.text_input] == ["Owner", "Name", "Comment"]
    assert at.text_input(key="brief_D1_ALERT-0014_owner").value == "Purchasing"
    assert at.date_input(key="brief_D1_ALERT-0014_due").value == date(2021, 4, 1)


@pytest.mark.parametrize("params", [{}, {"story": "D1"}, {"story": "D1", "alert": "ALERT-9999"},
                                    {"story": "D9", "alert": "ALERT-0014"}])
def test_brief_page_falls_back_to_home(monkeypatch, tmp_path, params):
    at = _app(monkeypatch, tmp_path, **params)
    assert not at.exception
    assert 'data-sdm-screen="home"' in _markup(at)


def test_a_click_without_a_name_records_nothing(monkeypatch, tmp_path):
    at = _app(monkeypatch, tmp_path, story="D1", alert="ALERT-0014")
    at.button(key="brief_D1_ALERT-0014_approve").click().run()
    assert not at.exception
    assert render.NO_NAME in _markup(at)
    assert not (tmp_path / "decisions.jsonl").exists()


def test_approve_records_the_ticked_options_and_shows_the_banner(monkeypatch, tmp_path):
    at = _app(monkeypatch, tmp_path, story="D1", alert="ALERT-0014", reviewer="Etienne")
    p = "brief_D1_ALERT-0014"
    assert at.text_input(key=f"{p}_name").value == "Etienne"
    at.checkbox(key=f"{p}_do3").uncheck()
    at.text_input(key=f"{p}_comment").input("Ask today")
    at.button(key=f"{p}_approve").click().run()
    assert not at.exception
    lines = (tmp_path / "decisions.jsonl").read_text().splitlines()
    d = json.loads(lines[-1])
    assert (d["run"], d["alert_id"], d["item_id"], d["action"]) == ("data/runs/dev", "ALERT-0014", "D1-014", "approve")
    assert (d["options"], d["owner"], d["due"], d["reviewer"], d["comment"]) == (
        [1, 2], "Purchasing", "2021-04-01", "Etienne", "Ask today")
    text = _markup(at)
    assert "Nothing was sent to Renesas or anyone else." in text
    assert "Approved by Etienne on" in text and "options 1 and 2, owner Purchasing, due 1 Apr 2021." in text


def test_edit_opens_the_plain_draft_then_records_it(monkeypatch, tmp_path):
    at = _app(monkeypatch, tmp_path, story="D1", alert="ALERT-0014", reviewer="Mia")
    p = "brief_D1_ALERT-0014"
    at.button(key=f"{p}_edit").click().run()
    assert not at.exception and not (tmp_path / "decisions.jsonl").exists()
    area = at.text_area(key=f"{p}_edited")
    assert not CODE.search(area.value) and "1. Ask Renesas to confirm our share of its output" in area.value
    area.input("Ask Renesas today.")
    at.button(key=f"{p}_edit").click().run()
    assert not at.exception
    d = json.loads((tmp_path / "decisions.jsonl").read_text().splitlines()[-1])
    assert d["action"] == "edit" and d["edited_note"] == "Ask Renesas today." and d["options"] == [1, 2, 3]
    assert "Edited and approved by Mia" in _markup(at) and "Ask Renesas today." in _markup(at)


def test_reject_records_no_options(monkeypatch, tmp_path):
    at = _app(monkeypatch, tmp_path, story="D3", alert="ALERT-0001", reviewer="Lea")
    at.button(key="brief_D3_ALERT-0001_reject").click().run()
    assert not at.exception
    d = json.loads((tmp_path / "decisions.jsonl").read_text().splitlines()[-1])
    assert d["run"] == "data/runs/test_final" and d["action"] == "reject" and d["options"] is None
    assert "Rejected by Lea on" in _markup(at) and "Nothing was sent to NXP and Infineon" in _markup(at)


@pytest.mark.parametrize("story,alert_id", [("D1", "ALERT-0008"), ("D5", "ALERT-0014"), ("D4", "ALERT-0020"),
                                            ("D4", "ALERT-0021")])
def test_other_states_render(monkeypatch, tmp_path, story, alert_id):
    at = _app(monkeypatch, tmp_path, story=story, alert=alert_id)
    assert not at.exception
    text, visible = _markup(at), _visible(at)
    assert f'data-sdm-alert="{alert_id}"' in text and render.DRAFTS in visible
    assert _visible_words(at) + 15 <= 500
    assert not CODE.search(re.sub(r"<[^>]+>", " ", visible))
    if story in ("D1", "D5"):  # no report: one tile with the flag words, no bars
        assert "not computed" in visible and render.H_STOCK not in visible
        assert "How the numbers add up" not in [e.label for e in at.expander]
    if story == "D1":
        assert "sdm-amber" in visible and "longest estimate so far, 22 Mar 2021, 90 days, CHF 6.2m" in visible
        assert "Not in the documents: " in visible  # the amber gap under an option stays
    if story == "D5":
        assert "low confidence" in visible and "could not tell which of our suppliers" in visible
    if story == "D4":
        assert render.H_STOCK_LANE in visible and "Extra sea days" in visible and "delay 12 days" in visible
        assert "12 extra days at sea" in "\n".join(m.value for m in _expander(at, "How the numbers add up").markdown)
