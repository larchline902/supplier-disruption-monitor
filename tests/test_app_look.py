"""The v4 look (docs/ux-plan.md section 9): chrome, marks, type and rhythm. Offline, no browser."""
import sys

from sdm.paths import ROOT

sys.path.insert(0, str(ROOT / "app"))

import ui  # noqa: E402


def test_nav_marks_the_current_page_and_keeps_the_labels():
    labels = [label for _, label, _, _ in ui.nav_items(None)]
    assert labels == ["Home", "Stories", "Quiet", "Run it on new news"]
    for current, on in (("", "home"), ("story", "story"), ("brief", "story"), ("quiet", "quiet"), ("run", "run")):
        keys = {page: key for page, _, _, key in ui.nav_items(current)}
        assert [p for p, k in keys.items() if k.startswith("sdmnavon_")] == [on], current
        assert all(k.startswith("sdmnav_") for p, k in keys.items() if p != on)
    assert all(not k.startswith("sdmnavon_") for _, _, _, k in ui.nav_items("unknown"))


def test_css_hides_streamlit_chrome_and_makes_the_bar_sticky():
    for selector in ('header[data-testid="stHeader"]', '[data-testid="stToolbar"]', '.stAppDeployButton', "#MainMenu"):
        assert selector in ui.CSS
    assert "position: sticky" in ui.CSS and "st-key-sdm_bar" in ui.CSS
    assert "border-bottom-color: var(--teal)" in ui.CSS  # the current page's 2px underline


def test_the_mark_is_one_drawing_in_three_places():
    import xml.etree.ElementTree as ET

    from PIL import Image

    svg = (ROOT / "app" / "static" / "mark.svg").read_text().strip()
    assert svg == ui.MARK_SVG
    root = ET.fromstring(svg)
    assert root.get("width") == root.get("height") == "24" and root.get("aria-hidden") == "true"
    assert {e.tag.split("}")[-1] for e in root} == {"path", "circle"} and "#1F6F5C" in svg
    png = Image.open(ui.FAVICON)
    assert png.size == (32, 32) and png.mode == "RGBA"
    assert png.getpixel((16, 16))[3] == 255 and png.getpixel((0, 0))[3] == 0  # the dot, a clear corner
    assert str(ui.FAVICON.name) in (ROOT / "app" / "app.py").read_text()


def test_the_display_face_is_bundled_with_its_licence_and_served_locally():
    import re

    fonts = ROOT / "app" / "static" / "fonts"
    files = sorted(f.name for f in fonts.iterdir())
    assert files == ["InstrumentSans-Bold.ttf", "OFL.txt"]
    assert "SIL Open Font License" in (fonts / "OFL.txt").read_text()
    urls = re.findall(r'url\("([^"]+)"\)', ui.CSS)
    assert urls == ["/app/static/fonts/InstrumentSans-Bold.ttf"]  # local, never fetched from the network
    assert not re.search(r"https?://", ui.CSS.replace("http://www.w3.org/2000/svg", ""))
    assert "enableStaticServing = true" in (ROOT / ".streamlit" / "config.toml").read_text()
    assert "font-variant-numeric: tabular-nums" in ui.CSS and "letter-spacing: -0.01em" in ui.CSS


def test_every_event_type_has_one_valid_glyph():
    import re
    import xml.etree.ElementTree as ET

    import render
    from sdm.corpus import EventType

    assert set(render.MARKS) == {e.value for e in EventType}
    ns = "{http://www.w3.org/2000/svg}"
    for kind in render.MARKS:
        svg = render.mark(kind)
        root = ET.fromstring(svg)  # well-formed
        assert root.tag == f"{ns}svg" and 16 <= int(root.get("width")) <= 20 and root.get("aria-hidden") == "true"
        shapes = list(root)
        assert shapes and all(s.get("stroke-width") in (None, "1.5") for s in shapes)
        filled = [s for s in shapes if s.get("fill") not in ("none", None)]
        assert bool(filled) == (kind == "site_incident"), kind  # no fill except the flame
        assert all(s.get("fill") == "currentColor" for s in filled) and "#" not in svg  # one colour, from CSS
        assert not re.search(r"<text|<title", svg)  # no words inside: the glyph never replaces them
    assert render.mark(None) == render.mark("unknown") == render.mark("other")


def test_story_kind_takes_the_key_warning_then_the_commonest():
    import render

    def a(i, kind):
        return {"alert_id": i, "triage": {"event_type": kind}}

    s = {"card": {"key_alert": "A2"}, "alerts": [a("A1", "logistics"), a("A2", "site_incident"), a("A3", "logistics")]}
    assert render.story_kind(s) == "site_incident"
    s["card"]["key_alert"] = None
    assert render.story_kind(s) == "logistics"
    assert render.story_kind({"card": {}, "alerts": []}) == "other"


def test_the_five_stories_get_the_glyph_of_their_kind():
    import render
    from sdm import inbox

    kinds = {s["story"]: render.story_kind(s) for s in inbox.story_index()}
    assert kinds == {"D1": "site_incident", "D3": "natural_hazard", "D2": "logistics", "D4": "logistics",
                     "D5": "trade_policy"}


def test_rhythm_hover_focus_and_buttons_are_in_the_css():
    import re

    css = ui.CSS
    grid = dict(re.findall(r"--s(\d): (\d+)px", css))
    assert grid == {"1": "8", "2": "16", "3": "24", "4": "32"}  # an 8px grid
    assert "transform: translateY(-1px)" in css and "border-color: var(--line-strong)" in css  # a 1px lift at most
    assert "box-shadow" not in css and "gradient" not in css  # no shadow, no gradient
    assert ":focus-visible" in css and "outline: 2px solid var(--teal)" in css
    assert '[data-testid="stBaseButton-secondary"] { background: #fff; border: 1px solid var(--teal)' in css
    assert "a:hover p { text-decoration: underline; }" in css


def test_the_supply_map_is_one_wordless_teal_drawing():
    import xml.etree.ElementTree as ET

    sys.path.insert(0, str(ROOT / "app" / "views"))
    import home

    svg = home.supply_map_svg()
    root = ET.fromstring(svg)
    assert root.get("width") == "320" and root.get("aria-hidden") == "true"
    assert "<text" not in svg and "<title" not in svg  # no words inside
    strokes = {e.get("stroke") for e in root if e.get("stroke")}
    assert strokes == {"#1F6F5C"} and sum(e.tag.endswith("path") for e in root) == 4
