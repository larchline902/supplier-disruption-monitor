"""Tests for the Home page (app/views/home.py): its pure helpers against the committed files, and
an offline smoke run of the page through streamlit.testing (no key, no network)."""
import importlib.util
import json
import re
import sys

import pytest

from sdm import inbox
from sdm import words as W
from sdm.brief import CODE_RE
from sdm.company import load_company
from sdm.inbox import Decision
from sdm.paths import ROOT

APP = ROOT / "app"
BANNED = re.compile(r"\b(fab|site|alert|outage|triage|exposure|cover)\b", re.I)


@pytest.fixture(scope="module")
def home():
    sys.path.insert(0, str(APP))
    spec = importlib.util.spec_from_file_location("home_view", APP / "views" / "home.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # __name__ is not "__main__", so the page body does not run
    return module


def surface(*texts: str) -> None:
    for text in texts:
        assert not CODE_RE.search(text), text
        assert not BANNED.search(text), text


def test_pick_story_falls_back_to_renesas(home):
    ids = ["D1", "D3", "D2", "D4", "D5"]
    assert home.pick_story("D5", ids) == "D5"
    assert home.pick_story(None, ids) == "D1"
    assert home.pick_story("D9", ids) == "D1"
    assert home.pick_story("d5", ids) == "D1"
    assert home.pick_story(None, ["live"]) == "live"


def words(text: str) -> int:
    return len(text.split())


def test_hero_uses_the_count_of_stories_read(home):
    rows = inbox.run_data("dev")["items"] + inbox.run_data("test_final")["items"]
    n, first, last = home.read_span(rows)
    assert (n, first, last) == (187, 2020, 2026)
    sentences = home.hero(n, first, last)
    assert len(sentences) == 4
    assert sentences[0] == home.HEADLINE == "An early-warning system for a factory's suppliers."
    assert "read 187 real news stories from 2020 to 2026" in sentences[2]
    assert sentences[3] == "Today that work is done by six people reading the news by hand."
    surface(*sentences)


def test_intro_is_the_planned_sentence(home):
    text = home.intro(187)
    assert text == ("Talgrat Drive Systems is a made-up Swiss maker of e-bike motors. This monitor read 187 real news "
                    "stories, flagged the ones that threaten a part Talgrat buys, worked out the money at stake, and "
                    "drafted what to do. A person approves every draft.")
    # The stranger test: a monitor reading news, a Swiss maker of e-bike motors, made up.
    assert "made-up" in text and "Swiss" in text and "e-bike motors" in text and "news" in text
    assert "read 12 real news" in home.intro(12)
    surface(text, home.CAPTION)


def test_flow_is_four_short_steps_with_the_v2_text_as_hover(home):
    flow = home.flow(2020, 2026)
    assert [x["label"] for x in flow] == ["Reads the news", "Finds what it hits", "Stock against stop",
                                          "A person approves"]
    assert flow[0]["sub"] == "real stories, 2020 to 2026"
    assert flow[3]["sub"] == "nothing is sent or ordered"
    assert "budget of" in flow[1]["hover"] or "budget of" in flow[2]["hover"]
    assert flow[3]["hover"] == "A person reads, edits and approves (people)"
    for x in flow:
        assert words(x["label"]) <= 4 and words(x["sub"]) <= home.SUB_MAX_WORDS, x
        surface(x["label"], x["sub"], x["hover"])
    assert home.CAPTION == "Today six people do this by reading the news by hand."


def test_tiles_equal_the_file_values(home):
    t = inbox.tile_numbers()
    truth = [s["truth"] for s in inbox.story_index()]
    tiles = home.tiles(t, truth, 187)
    assert [x["big"] for x in tiles] == [str(t["shocks"]), str(t["warnings"]), str(t["false_alarms"]),
                                         str(t["warning_days_d5"])] == ["5", "38", "0", "61"]
    assert [x["label"] for x in tiles] == ["real supply shocks", "warnings raised", "false alarms", "days of warning"]
    assert tiles[1]["sub"] == "out of 187 news stories read"
    assert tiles[2]["sub"] == "on 65 look-alike stories"
    # The v2 sentences are one hover away, not removed.
    assert tiles[0]["hover"] == ("5 real supply shocks, 2021 to 2025: a factory fire, a winter storm, a blocked "
                                 "canal, attacks on ships, an export ban.")
    assert "Renault" in tiles[2]["hover"]
    assert tiles[3]["hover"].endswith("before Europe's car-part makers raised the alarm.")
    for x in tiles:
        assert words(x["label"]) <= home.LABEL_MAX_WORDS and words(x["sub"]) <= home.SUB_MAX_WORDS, x
        surface(x["label"], x["sub"], x["hover"])


def test_tiles_follow_other_file_values(home):
    t = {"shocks": 2, "warnings": 7, "false_alarms": 1, "distractors": 9, "warning_days_d5": 3}
    tiles = home.tiles(t, [{"start": "2024-05-01"}, {"start": "2019-01-02"}], 40)
    assert [x["big"] for x in tiles] == ["2", "7", "1", "3"]
    assert tiles[0]["hover"].startswith("2 real supply shocks, 2019 to 2024:")
    assert tiles[1]["sub"] == "out of 40 news stories read" and tiles[2]["sub"] == "on 9 look-alike stories"


def test_card_view_shows_the_number_and_hides_the_sentences(home):
    by_id = {s["story"]: s["card"] for s in inbox.story_index()}
    fire = home.card_view(by_id["D1"])
    assert fire["title"] == "A fire at the only factory that makes our motor control chip"
    assert fire["meta"] == "Renesas, Naka factory, Japan · 19 Mar 2021 to 28 Apr 2021"
    assert (fire["value"], fire["label"], fire["red"]) == ("CHF 19.6m", "at risk", True)
    assert fire["stripe"] == W.SEVERITY_COLOUR[5]
    assert "Flagged the same day the fire started" in fire["hover"]
    assert "Up to CHF 19.6m of sales at risk" in fire["hover"]
    assert fire["hover"].startswith("Worst warning: critical")
    expected = {"D1": "CHF 19.6m at risk", "D5": "61 days of warning", "D3": "2 days to warn",
                "D2": "same-day warning", "D4": "same-day warning"}
    for sid, card in by_id.items():
        v = home.card_view(card)
        assert f"{v['value']} {v['label']}" == expected[sid]
        assert words(v["label"]) <= home.LABEL_MAX_WORDS
        assert v["red"] is (sid == "D1")
        surface(v["title"], v["meta"], v["value"], v["label"])


def test_card_view_without_number_or_severity(home):
    v = home.card_view({"title": "A live story"})
    assert v == {"stripe": "", "title": "A live story", "meta": "", "value": "", "label": "", "red": False,
                 "hover": ""}
    v = home.card_view({"title": "T", "who": "Renesas", "peak_severity": 9, "number": {}, "status": "Open"})
    assert v["stripe"] == "" and v["meta"] == "Renesas" and v["value"] == "" and v["hover"] == "Status: open."


def test_stripe_css(home):
    css = home.stripe_css("D1", "#A11E1E")
    assert css == "<style>.st-key-home_card_D1 { border-left-color: #A11E1E !important; }</style>"
    assert home.stripe_css("live_1", "#4C7DB8").startswith("<style>.st-key-home_card_live_1 ")
    assert home.stripe_css("D1", "") == ""
    assert home.stripe_css("D1 } body {", "#fff") == ""
    assert home.stripe_css("", "#fff") == ""


def test_value_line_reads_value_json(home):
    line = home.value_line(inbox.tile_numbers())
    assert line == ("Across the five shocks, the days of warning were worth up to CHF 1.6m in sales, against CHF 571 "
                    "for all the warnings' AI calls and reading time.")


def test_decision_badge(home):
    assert home.decision_badge(None) == ""
    d = Decision(run="data/runs/dev", alert_id="ALERT-0014", item_id="D1-004", action="approve", reviewer="Etienne",
                 decided_at="2026-12-09T10:00:00+00:00")
    assert home.decision_badge(d) == "Approved by Etienne on 9 Dec 2026"
    assert home.decision_badge(d.model_copy(update={"action": "edit"})).startswith("Approved with edits by")
    assert home.decision_badge(d.model_copy(update={"action": "reject"})).startswith("Rejected by")


def test_key_decision_matches_alert_and_item(home):
    s = next(x for x in inbox.story_index() if x["story"] == "D1")
    key = next(a for a in s["alerts"] if a["alert_id"] == s["card"]["key_alert"])
    d = Decision(run="data/runs/dev", alert_id=key["alert_id"], item_id=key["item_id"], action="approve",
                 reviewer="A", decided_at="2026-12-09T10:00:00+00:00")
    assert home.key_decision(s, {(key["alert_id"], key["item_id"]): d}) is d
    assert home.key_decision(s, {(key["alert_id"], "other-item"): d}) is None
    assert home.key_decision(s, {}) is None


def test_company_minute_counts_and_names(home):
    company = load_company()
    c = home.company_minute(company)
    assert c["counts"] == "20 suppliers, 22 factories, 3 logistics providers"
    assert len(c["products"]) == 5 and c["products"][0].startswith("Mid-drive motor (TD-M90): CHF 96m a year")
    assert len(c["parts"]) == len(company.parts) == 19
    chip = c["parts"][0]
    assert chip == {"part": "Motor control chip", "from": "Renesas, Naka factory, Japan",
                    "second": "None: our only supplier"}
    bms = next(p for p in c["parts"] if p["part"] == "Battery electronics chip")
    assert bms["from"] == "NXP, Austin factories, Texas, US"
    assert "STMicro" in bms["second"] and "12 weeks" in bms["second"]
    assert len(c["routes"]) == 2
    assert c["routes"][0].startswith("Sea route China to Rotterdam: 32 days")
    assert "44 days around the Cape of Good Hope" in c["routes"][0]
    surface(c["counts"], *c["products"], *c["routes"], *(" ".join(p.values()) for p in c["parts"]))


def test_steps_use_the_lookup_budget(home):
    steps = home.steps(8)
    assert len(steps) == 4 and "budget of 8 lookups" in steps[1][1]
    surface(*(a + " " + b for a, b in steps))


def test_timing_words(home):
    assert home.timing("D1", {"time_to_alert_days": 0}) == "the same day the fire started"
    assert home.timing("D3", {"time_to_alert_days": 2}) == "2 days after the power cuts began"
    assert home.timing("D4", {"warning_time_days": -1}) == "1 day after carriers paused their ships"
    assert home.timing("D5", {"warning_time_days": 61}) == "61 days before Europe's car-part makers raised the alarm"
    assert home.timing("D5", {"warning_time_days": 0}) == "the same day Europe's car-part makers raised the alarm"


def test_how_well_rows_read_the_evaluation_files(home):
    hw = inbox.how_well()
    rows = {label: (dev, test) for label, dev, test in home.how_well_rows(hw)}
    assert rows["Picks out the news that matters (F1 score, 1.00 is perfect)"] == ("0.96", "0.94")
    assert rows["False alarms per 100 look-alike stories"] == ("0", "0")
    assert rows["Citations that point at a clause that exists"] == ("112 of 112", "66 of 66")
    assert "The same day the fire started" in rows["First warning"][0]
    assert "61 days before" in rows["First warning"][1]
    assert home.prompt_line(hw) == ("A one-line prompt instead of the tuned one, on unseen news: 12.2 false alarms "
                                    "per 100 look-alikes, against 0 with the tuned prompt.")
    surface(*(f"{a} {b} {c}" for a, b, c in home.how_well_rows(hw)), *home.REAL, *home.HOW_WELL_LINES)


def test_one_decimal(home):
    assert home.one_decimal(0.0) == "0"
    assert home.one_decimal(12.195) == "12.2"
    assert home.one_decimal(16.666) == "16.7"


# Smoke test of the page itself, offline and without a key.

def _app(monkeypatch, tmp_path):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("SDM_DECISIONS_PATH", str(tmp_path / "decisions.jsonl"))
    return AppTest.from_file(str(APP / "app.py"), default_timeout=60)


def _markup(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def test_home_renders_without_a_key(monkeypatch, tmp_path):
    at = _app(monkeypatch, tmp_path).run()
    assert not at.exception
    text = _markup(at)
    assert 'data-sdm-screen="home"' in text and 'data-sdm-story="D1"' in text
    assert "An early-warning system for a factory&#x27;s suppliers." in text
    assert "A fire at the only factory that makes our motor control chip" in text
    assert [e.label for e in at.expander] == ["About", "How well it works"]
    about = "\n".join(m.value for m in at.expander[0].markdown)
    for heading in ("Talgrat in one minute", "How it works", "What is real and what is not"):
        assert heading in about
    assert "20 suppliers, 22 factories, 3 logistics providers" in about
    assert "Today that work is done by six people reading the news by hand." in about
    assert "worth up to CHF 1.6m in sales" in "\n".join(m.value for m in at.expander[1].markdown)
    # The brief preview, not the full brief.
    assert "Fire at Renesas, our only source for the motor control chip." in text
    assert "First step:" in text
    assert at.selectbox(key="home_story").value == "D1"


def test_home_opens_the_story_in_the_url(monkeypatch, tmp_path):
    at = _app(monkeypatch, tmp_path)
    at.query_params["story"] = "D5"
    at.run()
    assert not at.exception
    assert 'data-sdm-story="D5"' in _markup(at)
    assert at.selectbox(key="home_story").value == "D5"


def test_home_picker_writes_the_url(monkeypatch, tmp_path):
    at = _app(monkeypatch, tmp_path).run()
    at.selectbox(key="home_story").set_value("D3").run()
    assert not at.exception
    assert at.query_params["story"] == ["D3"] or at.query_params["story"] == "D3"
    assert 'data-sdm-story="D3"' in _markup(at)


def test_home_badge_shows_a_decision(monkeypatch, tmp_path):
    s = next(x for x in inbox.story_index() if x["story"] == "D1")
    key = next(a for a in s["alerts"] if a["alert_id"] == s["card"]["key_alert"])
    path = tmp_path / "decisions.jsonl"
    path.write_text(json.dumps({"run": "data/runs/dev", "alert_id": key["alert_id"], "item_id": key["item_id"],
                                "action": "approve", "reviewer": "Etienne",
                                "decided_at": "2026-12-09T10:00:00+00:00"}) + "\n")
    at = _app(monkeypatch, tmp_path).run()
    assert not at.exception
    assert "Approved by Etienne on 9 Dec 2026" in _markup(at)


def test_home_wrong_story_falls_back(monkeypatch, tmp_path):
    at = _app(monkeypatch, tmp_path)
    at.query_params["story"] = "ALERT-0014"
    at.run()
    assert not at.exception
    assert 'data-sdm-story="D1"' in _markup(at)


def _visible_text(at) -> str:
    """Text of the markdown outside the expanders and the footer; tags, styles and hover titles removed."""
    inside = {id(m) for e in at.expander for m in e.markdown}
    text = " ".join(m.value for m in at.markdown if id(m) not in inside and "sdm-footer" not in m.value)
    return re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", " ", text, flags=re.DOTALL))


def test_home_on_load_is_short_and_clean(monkeypatch, tmp_path):
    at = _app(monkeypatch, tmp_path).run()
    assert not at.exception
    text = _markup(at)
    # The flagged line and the outcome sentence left the cards: only in hover titles now.
    assert 'class="flagged"' not in text and 'class="outcome"' not in text
    assert 'title="Worst warning: critical: a stop longer than our stock. Flagged the same day' in text
    assert "st-key-home_card_D1 { border-left-color: #A11E1E" in text
    # Markdown only; the header links, buttons and picker add about 50 words in the browser (budget 400).
    shown = _visible_text(at)
    assert len(shown.split()) <= 330
    surface(shown)
