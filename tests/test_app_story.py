"""Tests for the story screen: the timeline helpers in app/timeline.py and an offline smoke test of
app/views/story.py through streamlit.testing (no key, no network)."""
import re
import sys
from pathlib import Path

import pytest

from sdm import brief, inbox
from sdm.company import default_company

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))

import timeline  # noqa: E402

CODE = re.compile(r"\b(S\d{2}|SS\d{2}|PT\d{2}|P[1-5]|L[1-5]|CASE-\d+|ALERT-\d+|D[1-5]-\d+|DX-\d+)\b")
BANNED = re.compile(r"\b(fabs?|sites?|alerts?|outages?|triage|exposure)\b", re.IGNORECASE)
COMPANY = default_company()
STORIES = {s["story"]: s for s in inbox.story_index()}
LOOKALIKES = inbox.lookalike_of()


def rows_of(sid):
    s = STORIES[sid]
    return timeline.story_rows(sid, inbox.items_with_headlines(s["run"]), LOOKALIKES)


# Rows and counts

@pytest.mark.parametrize("sid", list(STORIES))
def test_counts_add_up_and_warnings_match_the_story(sid):
    s, rows = STORIES[sid], rows_of(sid)
    c = timeline.counts(sid, rows, s["alerts"], LOOKALIKES)
    assert c["read"] == len(rows) == c["warnings"] + c["quiet"]
    assert c["warnings"] == len(s["alerts"]) == sum(1 for r in rows if r["alert"])
    assert c["lookalikes"] == sum(1 for r in rows if not r["alert"] and LOOKALIKES.get(r["item_id"]) == sid)


def test_d1_count_line_reads_from_the_run():
    s, rows = STORIES["D1"], rows_of("D1")
    line = timeline.count_sentence(timeline.counts("D1", rows, s["alerts"], LOOKALIKES))
    assert line == ("Read 32 stories about this period, raised 19 warnings, kept 13 quiet "
                    "(of which 7 look-alikes it did not fall for).")


def test_story_rows_take_lookalikes_and_skip_other_stories():
    rows = [{"item_id": "a", "disruption_id": "D1"}, {"item_id": "b", "disruption_id": "distractor"},
            {"item_id": "c", "disruption_id": "D2"}]
    assert [r["item_id"] for r in timeline.story_rows("D1", rows, {"b": "D1", "c": "D3"})] == ["a", "b"]
    assert [r["item_id"] for r in timeline.story_rows("D1", rows, {})] == ["a"]
    assert len(timeline.story_rows("live", rows, {})) == 3


# Header

def test_outcome_parts_split_monitor_and_world():
    parts = timeline.outcome_parts("Monitor: first warning on 19 Mar 2021. World: restarted 17 Apr.")
    assert parts == [("Monitor", "first warning on 19 Mar 2021."), ("World", "restarted 17 Apr.")]
    assert timeline.outcome_parts("") == []
    assert timeline.outcome_parts("Something else") == [("", "Something else")]


def test_last_update_is_latest_case_update_or_warning():
    assert timeline.last_update(STORIES["D1"]) == "2021-06-01"
    assert timeline.last_update({"cases": [], "alerts": [{"date": "2021-01-02"}]}) == "2021-01-02"
    assert timeline.last_update({}) == ""


# Timeline

def test_on_axis_ends_at_recovery_but_keeps_warnings():
    rows = [{"date": "2021-01-01", "alert": False}, {"date": "2021-03-01", "alert": True},
            {"date": "2021-03-02", "alert": False}]
    shown, later = timeline.on_axis(rows, {"recovery": "2021-02-01"})
    assert [r["date"] for r in shown] == ["2021-01-01", "2021-03-01"] and len(later) == 1
    assert timeline.on_axis(rows, {"recovery": None}) == (rows, [])
    assert timeline.on_axis(rows, None) == (rows, [])
    assert timeline.later_sentence([]) == ""
    assert timeline.later_sentence(later) == ("1 of these came after it was back to normal, so it is not on the "
                                              "timeline.")
    assert timeline.later_sentence(later * 6) == ("6 of these came after it was back to normal, so they are not on "
                                                  "the timeline.")


def test_points_mark_warnings_quiet_news_and_missing_estimates():
    s, rows = STORIES["D5"], rows_of("D5")
    pts = timeline.points(rows, s["alerts"])
    assert sum(p["kind"] == "warning" for p in pts) == 4
    ring = [p for p in pts if p.get("no_estimate")]
    assert len(ring) == 1 and ring[0]["date"] == "2025-06-20"
    assert all(brief.date_words(p["date"]) in p["title"] for p in pts)


def test_layout_reaches_ground_truth_dates_without_drawing_them():
    s, rows = STORIES["D1"], rows_of("D1")
    pts = timeline.points(timeline.on_axis(rows, s["truth"])[0], s["alerts"])
    lay = timeline.layout(pts, s["truth"])
    assert "2021-06-24" in lay["x_of"] and "2021-03-19" in lay["x_of"]
    assert all(p["kind"] != "anchor" for p in lay["points"])
    assert len(lay["points"]) == len(pts)
    assert timeline.end_label(s["truth"], lay) == "(back to normal)"


@pytest.mark.parametrize("sid", list(STORIES))
def test_timeline_svg_has_hover_text_and_no_codes(sid):
    s, rows = STORIES[sid], rows_of(sid)
    svg, lay = timeline.timeline_svg(s, rows, s["card"]["key_alert"])
    assert svg.startswith("<svg") and svg.endswith("</svg>")
    assert svg.count("<title>") >= len(lay["points"])
    visible = re.sub(r"<title>.*?</title>", "", svg)
    assert not CODE.search(visible)
    if s["truth"]["recovery"] is None:
        assert "(still ongoing)" in svg
    assert 'stroke-dasharray="5 4"' in svg  # the official day


def test_thin_gap_labels_blanks_crowded_labels_only():
    lay = {"gaps": [{"x1": 0, "x2": 40, "label": "3 months"}, {"x1": 40, "x2": 80, "label": "2 weeks"},
                    {"x1": 200, "x2": 240, "label": "5 weeks"}]}
    timeline.thin_gap_labels(lay)
    assert [g["label"] for g in lay["gaps"]] == ["3 months", "", "5 weeks"]


def test_svg_height_grows_with_the_stack():
    assert timeline.svg_height({"points": []}) == 120
    assert timeline.svg_height({"points": [{"level": 4}]}) == 160


# The stop line

def test_steps_merge_one_day_and_keep_the_longest():
    steps = timeline.steps(STORIES["D1"]["alerts"])
    assert [(s["date"], s["days"]) for s in steps] == [("2021-03-19", 60), ("2021-03-22", 90), ("2021-03-30", 120)]
    assert brief.money(steps[-1]["at_risk"]) == "CHF 19.6m"


def test_money_words_never_say_chf_0():
    assert timeline.money_words(0.0) == "stock covers it"
    assert timeline.money_words(19561643.8) == "CHF 19.6m at risk"
    assert timeline.step_label({"days": 60, "at_risk": 0.0}) == "60 days: stock covers it"
    for sid in STORIES:
        for s in timeline.steps(STORIES[sid]["alerts"]):
            assert "CHF 0" not in timeline.step_label(s)


def test_stop_heading_puts_the_sentence_on_hover():
    steps = timeline.steps(STORIES["D1"]["alerts"])
    out = timeline.stop_heading_html(steps)
    assert timeline.STOP_HEADING in out and timeline.NO_STOP not in out
    assert 'title="Longest stop reported so far: 60 days' in out
    empty = timeline.stop_heading_html([])
    assert timeline.NO_STOP in empty and 'title="None of these warnings put a length on a stop' in empty
    visible = re.sub(r'title="[^"]*"', "", empty)
    assert "None of these" not in visible


def test_step_sentence_and_svg():
    assert "no stop line" in timeline.step_sentence([])
    steps = timeline.steps(STORIES["D1"]["alerts"])
    s, rows = STORIES["D1"], rows_of("D1")
    _, lay = timeline.timeline_svg(s, rows)
    svg = timeline.steps_svg(steps, lay)
    assert "120 days: CHF 19.6m at risk" in svg and "60 days: stock covers it" in svg
    assert timeline.steps_svg([], lay) == ""
    assert timeline.steps_svg(steps, {"x_of": {}, "width": 900}) == ""


# The slider

def test_slider_labels_name_turning_points_and_same_day_warnings():
    labels = timeline.slider_labels(STORIES["D1"]["alerts"])
    assert len(labels) == 19 and len(set(labels.values())) == 19
    assert labels["ALERT-0001"] == "19 Mar 2021, first warning"
    assert labels["ALERT-0014"] == "30 Mar 2021 (third that day), stop now 120 days"
    assert labels["ALERT-0008"] == "23 Mar 2021, no stock estimate"
    for sid in STORIES:
        for text in timeline.slider_labels(STORIES[sid]["alerts"]).values():
            assert not CODE.search(text) and not BANNED.search(text)


def test_selected_alert_from_url_else_key_warning():
    alerts = STORIES["D1"]["alerts"]
    assert timeline.selected_alert(alerts, "ALERT-0008", "ALERT-0014") == "ALERT-0008"
    assert timeline.selected_alert(alerts, "ALERT-0099", "ALERT-0014") == "ALERT-0014"
    assert timeline.selected_alert(alerts, None, None) == "ALERT-0001"
    assert timeline.selected_alert([], "ALERT-0001", None) is None


# Quiet rows

def test_quiet_rows_put_lookalikes_first_with_reasons():
    s, rows = STORIES["D1"], rows_of("D1")
    q = timeline.quiet_rows("D1", rows, LOOKALIKES, inbox.quiet_reasons(s["run"]), COMPANY)
    assert len(q) == 13
    flags = [r["lookalike"] for r in q]
    assert flags == sorted(flags, reverse=True) and sum(flags) == 7
    assert all(r["reason"] for r in q)
    assert not any(CODE.search(r["reason"]) for r in q)
    assert timeline.quiet_rows("D1", [{"item_id": "x", "date": "2021-01-01", "alert": False}], {}, {},
                               COMPANY)[0]["reason"] == ""


def test_legend_is_three_short_labels_with_sentences_on_hover():
    out = timeline.legend_html(False)
    for label, hover in zip(timeline.LEGEND, timeline.LEGEND_HOVER):
        assert f"{label}</span>" in out and f'title="{hover}"' in out
    assert timeline.RING not in out and "red ring" not in out
    ring = timeline.legend_html(True)
    assert f"{timeline.RING}</span>" in ring and "red ring" in ring
    visible = re.sub(r'title="[^"]*"', "", ring)
    assert "red ring" not in visible


def _words(text):
    return len(text.split())


def test_labels_are_at_most_three_words_and_plain():
    labels = [*timeline.LEGEND, timeline.RING, timeline.STOP_HEADING, timeline.NO_STOP, timeline.SLIDER_LABEL,
              timeline.OTHER_STORIES, re.sub(r" \(\d+\)$", "", timeline.quiet_label(13))]
    for label in labels:
        assert _words(label) <= 3, label
        assert not CODE.search(label) and not BANNED.search(label), label
    hovers = [*timeline.LEGEND_HOVER, timeline.RING_HOVER, timeline.SLIDER_HELP]
    for text in labels + hovers:
        assert "\u2014" not in text and "!" not in text


def test_quiet_label_counts():
    assert timeline.quiet_label(13) == "News kept quiet (13)"
    assert timeline.quiet_label(0) == "News kept quiet (0)"


def test_header_hover_has_dates_and_last_update():
    s = STORIES["D1"]
    assert timeline.header_hover(s["card"], timeline.last_update(s)) == ("19 Mar 2021 to 28 Apr 2021; "
                                                                         "last update 1 Jun 2021")
    assert timeline.header_hover({}, "2021-01-02") == "last update 2 Jan 2021"
    assert timeline.header_hover({"dates": "1 Jan 2021"}, "") == "1 Jan 2021"
    assert timeline.header_hover({}, "") == ""


# The page, offline

def _app(**params):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(APP / "app.py"), default_timeout=60)
    for k, v in params.items():
        at.query_params[k] = v
    at.switch_page("views/story.py")
    return at.run()


def _marker(at):
    return next(m.value for m in at.markdown if "data-sdm-screen" in m.value)


def test_story_page_renders_offline_with_the_alert_from_the_url():
    at = _app(story="D1", alert="ALERT-0008")
    assert not at.exception
    assert 'data-sdm-screen="story"' in _marker(at) and 'data-sdm-alert="ALERT-0008"' in _marker(at)
    assert at.select_slider[0].value == "ALERT-0008"
    at.select_slider[0].set_value("ALERT-0009").run()
    assert not at.exception
    assert at.query_params["alert"] == ["ALERT-0009"] or at.query_params["alert"] == "ALERT-0009"
    assert 'data-sdm-alert="ALERT-0009"' in _marker(at)


def test_story_page_defaults_to_the_key_warning_and_shows_no_codes():
    at = _app(story="D5")
    assert not at.exception
    assert 'data-sdm-alert="ALERT-0011"' in _marker(at)
    text = "\n".join(m.value for m in at.markdown if "data-sdm-screen" not in m.value)
    text = re.sub(r"<title>.*?</title>", "", text)
    text = re.sub(r'href="[^"]*"', "", text)
    assert not CODE.search(text)


def _visible(at):
    """Markdown text outside expanders, hovers and links: what a reader sees on load."""
    import html as _html

    inside = {id(m) for e in at.expander for m in e.markdown}
    text = "\n".join(m.value for m in at.markdown if id(m) not in inside and "data-sdm-screen" not in m.value)
    text = re.sub(r"<title>.*?</title>", "", text, flags=re.DOTALL)
    text = re.sub(r"<style>.*?</style>", "", text, flags=re.DOTALL)
    text = re.sub(r'(title|href|style|class|viewBox|d)="[^"]*"', "", text)
    return _html.unescape(re.sub(r"<[^>]+>", " ", text))


@pytest.mark.parametrize("sid", ["D1", "D2", "D3", "D4", "D5"])
def test_story_page_shows_the_preview_not_the_full_brief(sid):
    at = _app(story=sid)
    assert not at.exception
    text = _visible(at)
    assert "First step" in text or "Stock" in text
    assert not CODE.search(text) and not BANNED.search(text)
    # The full brief is one click away, not inline.
    assert "What we buy from them" not in text and "Decision" not in text
    assert not at.button and not at.checkbox
    links = [p.label for p in at.get("page_link")]
    assert links.count("Read the full brief") == 1 and "Open this warning on its own page" not in links
    assert [e.label for e in at.expander] == [timeline.quiet_label(len(timeline.quiet_rows(
        sid, rows_of(sid), LOOKALIKES, inbox.quiet_reasons(STORIES[sid]["run"]), COMPANY))), timeline.OTHER_STORIES]
    assert len(text.split()) < 450


def test_story_page_keeps_the_explanations_one_click_away():
    at = _app(story="D1")
    quiet, others = at.expander
    assert any("of these came after it was back to normal" in m.value for m in quiet.markdown)
    labels = [p.label for p in others.get("page_link")]
    assert len(labels) == 5 and STORIES["D2"]["card"]["title"] in labels
    marks = "\n".join(m.value for m in at.markdown)
    assert 'title="19 Mar 2021 to 28 Apr 2021; last update 1 Jun 2021"' in marks
    assert at.select_slider[0].label == timeline.SLIDER_LABEL and at.select_slider[0].help == timeline.SLIDER_HELP


def test_unknown_story_falls_back_to_home():
    at = _app(story="D9")
    assert not at.exception
    assert 'data-sdm-screen="home"' in _marker(at)
