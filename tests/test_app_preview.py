"""Tests for the shared numbers row and brief preview (app/preview.py), offline and keyless."""
import re
import sys

from sdm import brief, inbox
from sdm.paths import ROOT

sys.path.insert(0, str(ROOT / "app"))

import preview

STORIES = {s["story"]: s for s in inbox.story_index()}


def key(story: str) -> tuple[dict, dict]:
    s = STORIES[story]
    return s, next(a for a in s["alerts"] if a["alert_id"] == s["card"]["key_alert"])


def text(markup: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup)).strip()


def test_numbers_html_shows_value_and_label_and_hides_the_sentence():
    nums = [{"label": "Stock", "value": "75 days", "hover": "Our stock lasts 75 days."},
            {"label": "Sales at risk", "value": "CHF 19.6m", "hover": "Sales <b>at risk</b>."}]
    html = preview.numbers_html(nums)
    assert text(html) == "75 days Stock CHF 19.6m Sales at risk"
    assert 'title="Our stock lasts 75 days."' in html and "&lt;b&gt;" in html
    assert html.count('class="sdm-num red"') == 1


def test_numbers_html_prints_the_sentence_for_the_single_tile():
    nums = [{"label": "Stock", "value": "not computed", "hover": "The monitor gave no stop length."}]
    assert "The monitor gave no stop length." in text(preview.numbers_html(nums, show_hover=True))
    assert "The monitor gave no stop length." not in text(preview.numbers_html(nums))
    assert 'class="sdm-num amber"' in preview.numbers_html(nums)


def test_preview_of_the_renesas_key_warning():
    pv = preview.preview_of(*key("D1"))
    assert pv["headline"]["text"] == "Fire at Renesas, our only source for the motor control chip."
    assert [n["value"] for n in pv["numbers"]] == ["75 days", "120 days", "45 days", "CHF 19.6m"]
    assert pv["first_option"] == "Ask Renesas for our share"


def test_every_key_preview_is_short_and_plain():
    for story in STORIES:
        pv = preview.preview_of(*key(story))
        words = " ".join([pv["headline"]["text"], pv["first_option"]]
                         + [f'{n["value"]} {n["label"]}' for n in pv["numbers"]])
        assert brief.word_count(words) <= 45, (story, words)
        assert not brief.CODE_RE.search(words)
