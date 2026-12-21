"""Tests for the plain-language views (src/sdm/brief.py) on every warning of both committed runs."""
import re
from datetime import date

import pytest

from sdm import brief, inbox
from sdm.company import default_company

CODE = re.compile(r"\b(S\d{2}|SS\d{2}|PT\d{2}|P[1-5]|L[1-5]|CASE-\d+|ALERT-\d+|D[1-5]-\d+|DX-\d+)\b")
BANNED = re.compile(r"\b(fabs?|sites?|alerts?|outages?|triage|exposure|days of cover|cover days)\b", re.IGNORECASE)
COMPANY = default_company()
STORIES = inbox.story_index()
CORPUS = inbox.corpus_items()
WARNINGS = [(s, a) for s in STORIES for a in s["alerts"]]
BY_ID = {(s["story"], a["alert_id"]): (s, a) for s, a in WARNINGS}


def view(story, alert):
    return brief.brief_view(alert, CORPUS[alert["item_id"]], story["alerts"], COMPANY)


def generated(v):
    """Text the app writes itself: headline, labels, sentences; not quotes of news, clauses or model text."""
    c = v["cover"]
    parts = [v["headline"]["text"], v["headline"]["severity_word"], *v["buy"], *c.get("sentences", []),
             c.get("total", ""), c.get("depends", ""), *c.get("estimates", []), c.get("box", ""), *c["flags"],
             *[o["label"] for o in v["options"]], *[r["label"] for o in v["options"] for r in o["rests_on"]], v["cost"]]
    return "\n".join(parts)


def test_there_are_38_warnings_in_five_stories():
    assert len(WARNINGS) == 38
    assert [s["story"] for s in STORIES] == ["D1", "D3", "D2", "D4", "D5"]


@pytest.mark.parametrize("key", list(BY_ID))
def test_every_warning_renders_without_codes(key):
    story, alert = BY_ID[key]
    v = view(story, alert)
    assert not CODE.search(brief.surface_text(v)), CODE.search(brief.surface_text(v))
    assert not BANNED.search(generated(v)), BANNED.search(generated(v))
    assert not re.search(r"CHF 0\b(?!\.)", brief.surface_text(v))
    assert v["headline"]["text"][0].isupper() and v["headline"]["date"]


@pytest.mark.parametrize("key", list(BY_ID))
def test_stock_segments_add_up_to_the_report(key):
    _, alert = BY_ID[key]
    report = brief.report_of(alert)
    if not report:
        return
    for p in report["products"]:
        segs = brief.cover_path(COMPANY, p["driving_part_id"], p["product_id"])
        assert sum(d for _, d in segs) == p["cover_days"]


def test_renesas_key_brief_reads_as_the_plan_says():
    story, alert = BY_ID[("D1", "ALERT-0014")]
    v = view(story, alert)
    assert v["headline"]["long"].startswith("Renesas, our only source for the motor control chip")
    assert "Naka factory" in v["headline"]["long"] and "120 days" in v["headline"]["long"]
    assert v["headline"]["severity_word"].startswith("critical")
    c = v["cover"]
    assert c["state"] == "gap"
    assert c["sentences"][0] == ("Covered 75 days (45 days of chips + 10 of controller boards + 20 of finished motors). "
                                 "The stop is put at 120 days, the monitor's reading of Reuters via Malay Mail. "
                                 "45 days short: CHF 11.8m.")
    assert "CHF 19.6m" in c["total"] and "CHF 162m" in c["depends"]
    assert "At the 100-day estimate of 31 Mar 2021: 25 days short, CHF 10.7m." in c["estimates"]
    assert v["options"][0]["label"] == "Ask Renesas to confirm our share of its output"
    assert v["options"][0]["rests_on"][1]["label"].startswith("Our contract with Renesas, clause 1")
    assert v["cost"] == "This warning cost USD 0.016 in model calls."


def test_no_estimate_box_names_the_last_estimate():
    story, alert = BY_ID[("D1", "ALERT-0008")]
    c = view(story, alert)["cover"]
    assert c["state"] == "none"
    assert "refused to estimate" in c["box"] and "22 Mar 2021, 90 days, CHF 6.2m, still stands" in c["box"]


def test_lane_warning_says_stock_covers_the_extra_days():
    story, alert = BY_ID[("D4", "ALERT-0021")]
    v = view(story, alert)
    assert v["headline"]["long"].startswith("Carriers paused sailings on the sea routes from China and Malaysia")
    assert v["cover"]["state"] == "no_gap" and "12 extra days at sea" in v["cover"]["total"]


def test_money_and_dates():
    assert brief.money(19561644) == "CHF 19.6m"
    assert brief.money(162e6) == "CHF 162m"
    assert brief.money(444000) == "CHF 0.44m"
    assert brief.money(570.7) == "CHF 571"
    assert brief.date_words("2021-03-30") == "30 Mar 2021"
    assert brief.date_words(date(2025, 4, 4)) == "4 Apr 2025"
    assert brief.join_words(["a", "b", "c"]) == "a, b and c"


def test_plain_text_replaces_codes():
    text = "Ask S01 about PT01 at SS01 for P1 via L1 [1][4], see C-S01-SC-1."
    out = brief.plain_text(text, COMPANY)
    assert not CODE.search(out) and "[1]" not in out
    assert "Renesas" in out and "motor control chip" in out and "Naka factory" in out


def test_outcome_line_rules():
    alerts = [a for s in STORIES if s["story"] == "D1" for a in s["alerts"]]
    assert brief.outcome_line(alerts, 0, None, "", None) == "Up to CHF 19.6m of sales at risk if nothing is done"
    d5 = next(s for s in STORIES if s["story"] == "D5")
    scenario = {"outage_days": 120, "alert_revenue_at_risk_chf": 7347945}
    line = brief.outcome_line(d5["alerts"], 61, scenario, "Europe's car-part makers raised the alarm", None)
    assert line.startswith("Had the stop lasted 120 days") and "CHF 7.3m" in line and "Flagged" not in line
    d4 = next(s for s in STORIES if s["story"] == "D4")
    assert brief.outcome_line(d4["alerts"], -1, None, "", 12).startswith("Stock absorbed the 12 extra days at sea")
    for s in STORIES:
        assert not re.search(r"CHF 0\b(?!\.)", s["card"]["outcome"])


def test_story_cards():
    cards = {s["story"]: s["card"] for s in STORIES}
    assert cards["D1"]["key_alert"] == "ALERT-0014"
    assert cards["D1"]["flagged"].startswith("Flagged the same day the fire started")
    assert cards["D5"]["flagged"].startswith("Flagged 61 days before")
    assert cards["D3"]["status"] == "Impacted" and "still open" in cards["D3"]["flagged"]
    for card in cards.values():
        assert not CODE.search(" ".join(str(v) for k, v in card.items() if k not in ("story", "key_alert")))


def test_key_alert_is_the_earliest_at_peak_severity():
    alerts = [{"alert_id": "A2", "date": "2021-01-02", "triage": {"severity": 5}},
              {"alert_id": "A1", "date": "2021-01-01", "triage": {"severity": 4}},
              {"alert_id": "A3", "date": "2021-01-03", "triage": {"severity": 5}}]
    assert brief.key_alert(alerts)["alert_id"] == "A2"
    assert brief.key_alert([]) is None


def test_quiet_groups():
    assert brief.quiet_group({"closed_cases": ["CASE-1"], "is_relevant": True, "linked_ids": ["S01"]}, False) == "recovery"
    assert brief.quiet_group({"closed_cases": [], "is_relevant": False, "linked_ids": []}, True) == "lookalike"
    assert brief.quiet_group({"closed_cases": [], "is_relevant": False, "linked_ids": []}, False) == "not_ours"
    assert brief.quiet_group({"closed_cases": [], "is_relevant": False, "linked_ids": ["S01"]}, False) == "mentions"
    assert brief.quiet_group({"closed_cases": [], "is_relevant": True, "linked_ids": ["S01"]}, False) == "minor"


def test_timeline_layout_compresses_long_gaps_and_stacks_one_day():
    points = [{"date": "2021-01-01", "kind": "quiet"}, {"date": "2021-01-01", "kind": "warning", "severity": 4},
              {"date": "2021-01-05", "kind": "warning", "severity": 3}, {"date": "2022-05-01", "kind": "quiet"}]
    layout = brief.timeline_layout(points, width=500, pad=50)
    xs = layout["x_of"]
    assert xs["2021-01-01"] == 50 and xs["2022-05-01"] == 450
    assert (xs["2021-01-05"] - 50) / (450 - 50) == pytest.approx(4 / 18, rel=1e-3)
    assert [p["level"] for p in layout["points"] if p["date"] == "2021-01-01"] == [0, 1]
    assert layout["gaps"][0]["label"] == "16 months"
    svg = brief.timeline_svg(layout, official="2021-01-05", official_title="the day it hit officially")
    assert svg.startswith("<svg") and "<a " not in svg and "stroke-dasharray" in svg and "<title>" in svg
    assert brief.timeline_layout([])["points"] == []


def test_bars_svg_draws_each_segment():
    story, alert = BY_ID[("D1", "ALERT-0014")]
    rows = brief.bar_rows(alert, COMPANY)
    svg = brief.bars_svg(rows)
    assert svg.count("<rect") == 9 + 3  # three segments per product plus a shortfall each
    assert "45 days short" in svg and brief.bars_svg([]) == ""


def test_bars_svg_date_axis_from_the_story_start_with_today():
    story, alert = BY_ID[("D1", "ALERT-0014")]
    rows = brief.bar_rows(alert, COMPANY)
    svg = brief.bars_svg(rows, start="2021-03-19", today=alert["date"])
    assert svg.count("<rect") == 9 + 3  # the date axis adds no bars
    assert "19 Mar 2021" in svg and "17 Jul 2021" in svg  # the story's open date and the end of the 120 days
    assert "today, 30 Mar" in svg and "stop ends 17 Jul 2021" in svg
    assert ">May<" in svg and ">Jun<" in svg and "day 0" not in svg  # Apr is too close to the start label
    # Without a start the axis stays in days, as before.
    assert "day 0" in brief.bars_svg(rows) and "today" not in brief.bars_svg(rows)
    # A warning date later than every bar stretches the axis to show it.
    late = brief.bars_svg(rows, start="2021-03-19", today="2021-09-01")
    assert "today, 1 Sep" in late and "1 Sep 2021" in late
    lane = brief.bars_svg(rows, start="2021-03-19", stop_word="delay")
    assert "delay 120 days" in lane and "today" not in lane


def test_small_helpers():
    assert brief.usd(0.0164) == "USD 0.016" and brief.days(1) == "1 day" and brief.days(3) == "3 days"
    assert brief.gaps_view(["a", "b", "c", "d", "e"]) == {"shown": ["a", "b", "c"], "more": 2}
    assert brief.gap_words(490) == "16 months" and brief.gap_words(21) == "3 weeks" and brief.gap_words(5) == "5 days"
    assert brief.plain_heading("Fab restart time") == "Factory restart time"
    assert brief.plain_heading("Magnets: PT06 without alternative") == "Magnets: rotor magnets (hub) without alternative"
    assert brief.story_status([{"status": "closed"}]) == "Closed"
    assert brief.story_status([{"status": "open", "stage": "impact", "updated": "2021-05-04"}]) == "Impacted"
    assert brief.story_status([{"status": "open", "stage": "early", "updated": "2021-05-04"}]) == "Monitoring"
    assert "Renesas" in brief.quiet_reason("S01 is not affected.", COMPANY)
    assert brief.count_line(25, 19, 6, 3) == ("Read 25 stories about this period, raised 19 warnings, kept 6 quiet "
                                             "(of which 3 look-alikes it did not fall for).")
    assert brief.count_line(5, 2, 3, 0).endswith("kept 3 quiet.")


def test_longest_so_far_only_steps_up():
    d1 = next(s for s in STORIES if s["story"] == "D1")
    steps = brief.longest_so_far(d1["alerts"])
    assert [s["days"] for s in steps] == sorted(s["days"] for s in steps)
    assert steps[-1]["days"] == 120 and round(steps[-1]["at_risk"]) == 19561644


def test_turning_points_start_with_the_first_warning():
    d1 = next(s for s in STORIES if s["story"] == "D1")
    points = brief.turning_points(d1["alerts"])
    assert points[0] == "ALERT-0001" and "ALERT-0014" in points and len(points) < len(d1["alerts"])


def test_second_supplier_sentence_only_caps_when_it_shortens_the_stop():
    story, alert = BY_ID[("D5", "ALERT-0011")]
    sentences = view(story, alert)["cover"]["sentences"]
    assert any("needs 10 weeks before its parts can be used, longer than the stop" in s for s in sentences)
    assert not any("counts at most 30 days" in s for s in sentences)



def test_story_card_says_open_or_closed_without_a_date():
    """Stories can close and reopen, so the card says only whether it is closed; the story page has the dates."""
    expected = {"D1": "now closed", "D2": "now closed", "D3": "still open", "D4": "now closed", "D5": "now closed"}
    for s in STORIES:
        card = brief.story_card(s["story"], s["alerts"], s["cases"], s["alerts"][0]["date"], 0, None, None)
        assert card["flagged"].endswith(expected[s["story"]]), (s["story"], card["flagged"])


# v3: the text diet (docs/ux-plan.md section 8)

@pytest.mark.parametrize("key", list(BY_ID))
def test_every_headline_is_at_most_20_words_and_plain(key):
    story, alert = BY_ID[key]
    v = view(story, alert)
    h = v["headline"]["text"]
    assert brief.word_count(h) <= brief.HEADLINE_MAX_WORDS
    assert not CODE.search(h) and not BANNED.search(h)
    assert "the stop is put" not in h  # the stop lives in the numbers


def test_renesas_short_headline():
    story, alert = BY_ID[("D1", "ALERT-0014")]
    assert view(story, alert)["headline"]["text"] == "Fire at Renesas, our only source for the motor control chip."


def test_no_fire_is_claimed_for_several_suppliers():
    # The Honda shortage news links Renesas (fire) and NXP and Infineon (Texas storm): no "Fire at".
    story, alert = BY_ID[("D1", "ALERT-0019")]
    h = view(story, alert)["headline"]
    assert h["text"].startswith("Production hit at three of our chip suppliers") and "Fire" not in h["text"]
    for key, (story, alert) in BY_ID.items():
        if view(story, alert)["headline"]["text"].startswith("Fire at"):
            assert len(set(alert["linked_ids"]["supplier_ids"])) == 1, key


def test_numbers_for_a_gap():
    story, alert = BY_ID[("D1", "ALERT-0014")]
    n = view(story, alert)["numbers"]
    assert [(t["label"], t["value"]) for t in n] == [("Stock", "75 days"), ("Stop", "120 days"),
                                                    ("Days short", "45 days"), ("Sales at risk", "CHF 19.6m")]
    # Each hover explains its own tile; the Stock tile names the worst-hit product.
    assert n[0]["hover"].startswith("Mid-drive motor (TD-M90), the worst hit: Covered 75 days (45 days of chips")
    assert n[2]["hover"] == ("Days short by product: mid-drive motor (TD-M90) 45; cargo hub motor (TD-H45) 40; "
                             "servo motor and drive (TD-S400) 45.")
    assert n[3]["hover"].startswith("Sales we could lose if nothing is done: CHF 19.6m")


def test_numbers_without_a_gap_on_a_lane_and_on_a_supplier():
    story, alert = BY_ID[("D4", "ALERT-0021")]
    lane = view(story, alert)["numbers"]
    assert [(t["label"], t["value"]) for t in lane] == [("Stock", "55 to 80 days"), ("Extra sea days", "12 days"),
                                                       ("Shortfall", "none"), ("Sales involved", "CHF 226m a year")]
    story, alert = BY_ID[("D5", "ALERT-0011")]
    supplier = view(story, alert)["numbers"]
    assert [t["label"] for t in supplier] == ["Stock", "Stop", "Shortfall", "Sales involved"]
    assert supplier[1]["value"] == "30 days"
    assert lane[2]["hover"] == "Our stock lasts longer than the extra days at sea: no sales at risk."
    assert supplier[2]["hover"] == "Our stock lasts longer than the stop: no sales at risk."


def test_numbers_without_a_report():
    story, alert = BY_ID[("D1", "ALERT-0008")]
    n = view(story, alert)["numbers"]
    assert len(n) == 1 and n[0]["label"] == "Stock" and n[0]["value"] == "not computed"
    assert "refused to estimate" in n[0]["hover"]


@pytest.mark.parametrize("key", list(BY_ID))
def test_tiles_rows_and_cards_keep_their_word_limits(key):
    story, alert = BY_ID[key]
    v = view(story, alert)
    for t in v["numbers"]:
        assert brief.word_count(t["label"]) <= 3 and t["value"] and t["hover"]
        assert not re.search(r"CHF 0\b(?!\.)", t["value"])
    for r in v["buy_rows"]:
        assert brief.word_count(" ".join(r.values())) <= 12, r
    for c in v["cards"]:
        assert brief.word_count(c["headline"]) <= 8 and brief.word_count(c["line"]) <= 26
        assert all(not CODE.search(n) for n in c["sources_short"])
        assert not CODE.search(c["headline"] + c["line"] + c["gap_line"])


def test_option_cards_name_sources_without_quotes():
    story, alert = BY_ID[("D1", "ALERT-0014")]
    first = view(story, alert)["cards"][0]
    assert first["headline"] == "Ask Renesas for our share"
    assert "Our contract with Renesas, clause 1" in first["sources_short"]
    assert first["rests_on"] and first["action"].startswith("Propose that purchasing")


def test_brief_preview_and_card_numbers():
    story, alert = BY_ID[("D1", "ALERT-0014")]
    v = view(story, alert)
    p = brief.brief_preview(v, v["cards"], v["numbers"])
    assert p["first_option"] == "Ask Renesas for our share" and len(p["numbers"]) == 4
    numbers = {s["story"]: s["card"]["number"] for s in STORIES}
    assert numbers["D1"] == {"value": "CHF 19.6m", "label": "at risk"}
    assert numbers["D5"] == {"value": "61 days", "label": "of warning"}
    assert numbers["D3"] == {"value": "2 days", "label": "to warn"}
    assert numbers["D2"] == numbers["D4"] == {"value": "same-day", "label": "warning"}
    assert all(brief.word_count(n["label"]) <= 3 for n in numbers.values())
    # Without an event date (a live story) there is no warning-speed number to claim.
    d1 = next(s for s in STORIES if s["story"] == "D1")
    assert brief.card_number([a for a in d1["alerts"] if a["alert_id"] == "ALERT-0001"], None, None) == {}
    assert brief.card_number([], None, "2021-03-19") == {}
    assert {s["story"]: s["card"]["peak_severity"] for s in STORIES}["D1"] == 5


def test_first_sentence_and_cut():
    assert brief.first_sentence("One two. Three four.") == "One two."
    assert brief.first_sentence(" ".join(["word"] * 30), 25).endswith("...")
    # The cut falls at the last clause break in the second half, never mid-phrase.
    long = ("Propose that purchasing asks the supplier to confirm our motor control chip allocation under the "
            "contract's allocation clause and to quote the clause number in its reply to us today.")
    assert brief.first_sentence(long) == ("Propose that purchasing asks the supplier to confirm our motor control "
                                          "chip allocation under the contract's allocation clause...")
    commas = "Ask the supplier to confirm in writing: which lines are hit, whether tools are affected, and when " * 2
    assert brief.first_sentence(commas, 20) == ("Ask the supplier to confirm in writing: which lines are hit, whether "
                                                "tools are affected...")
    assert brief._cut("a, b c d e f g h", 4) == "a, b c d..."  # a break in the first half is not used
    assert brief.money(64e6) == "CHF 64m" and brief.money(6246575) == "CHF 6.2m"
