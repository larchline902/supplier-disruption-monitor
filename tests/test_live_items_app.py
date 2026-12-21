"""Live items in the app: any number of them, each its own story, with or without a warning.

The seven committed items are the live week of November 2026 (eval/live.md). None raised a warning,
which is the case the app first failed on: two live items shared one id and Home stopped rendering."""
import sys

import pytest

from sdm import brief, inbox
from sdm import words as W
from sdm.paths import ROOT

APP = ROOT / "app"


def _page(monkeypatch, tmp_path, page: str | None = None, **params):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("SDM_DECISIONS_PATH", str(tmp_path / "decisions.jsonl"))
    at = AppTest.from_file(str(APP / "app.py"), default_timeout=90)
    for k, v in params.items():
        at.query_params[k] = v
    if page:
        at.switch_page(f"views/{page}.py")
    return at


def _markup(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def test_live_story_ids():
    assert W.live_story_id("live/LV-002") == "live-LV-002"
    assert W.is_live("live-LV-002") and W.is_live("live") and not W.is_live("D1") and not W.is_live(None)


def test_count_line_reads_well_for_one_story():
    assert brief.count_line(1, 0, 1, 0) == "Read 1 story about this period, raised 0 warnings, kept 1 quiet."
    assert brief.count_line(3, 1, 2, 0) == "Read 3 stories about this period, raised 1 warning, kept 2 quiet."
    assert brief.date_words("") == "" and brief.date_words(None) == ""


def test_every_live_item_is_its_own_story(with_live_runs):
    stories = inbox.story_index()
    ids = [s["story"] for s in stories]
    assert len(ids) == len(set(ids))                                   # no two stories share an id
    live = [s for s in stories if W.is_live(s["story"])]
    assert [s["story"] for s in stories if not W.is_live(s["story"])] == list(W.STORY_ORDER)
    assert len(live) == 7 and all(s["story"] == W.live_story_id(s["run"]) for s in live)
    titles = [s["card"]["title"] for s in live]
    assert len(set(titles)) == 7 and all(0 < len(t) <= 80 for t in titles)   # the headline tells them apart
    assert all(s["card"]["dates"] == "" and s["card"]["key_alert"] is None for s in live if not s["alerts"])


def test_home_shows_the_five_stories_with_live_items_present(with_live_runs, monkeypatch, tmp_path):
    at = _page(monkeypatch, tmp_path).run()
    assert not at.exception
    text = _markup(at)
    assert "The five stories" in text and "home_card_live" not in text
    assert "live-LV" not in text


def test_run_screen_lists_the_live_items_without_a_key(with_live_runs, monkeypatch, tmp_path):
    at = _page(monkeypatch, tmp_path, "run").run()
    assert not at.exception
    text = _markup(at)
    assert "here are the 7 items the team ran live" in text
    assert "China extends rare earth export suspension to January 2027" in text
    assert text.count("No warning") == 7


@pytest.mark.parametrize("story", ["live-LV-001", "live-LV-002", "live-LV-007"])
def test_story_page_renders_a_live_item_without_a_warning(with_live_runs, monkeypatch, tmp_path, story):
    sys.path.insert(0, str(APP))
    at = _page(monkeypatch, tmp_path, "story", story=story).run()
    assert not at.exception
    text = _markup(at)
    assert "Read 1 story about this period, raised 0 warnings, kept 1 quiet." in text
