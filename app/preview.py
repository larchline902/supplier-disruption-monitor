"""The two pieces a brief shares with Home and Story (docs/ux-plan.md section 8): the row of big
numbers and the brief preview.

numbers_html turns brief.cover_numbers into a row of tiles: a big value, a label of at most three
words, and the v2 sentence as the hover. render_preview draws the headline, that row, the first
option's headline and one link to the full brief. Both read ui.view_of; nothing here calls a model.
"""
import streamlit as st
import ui

from sdm import brief

CSS = """
<style>
.sdm-nums { display: flex; flex-wrap: wrap; gap: 10px; margin: .6rem 0 .5rem; }
.sdm-num { flex: 1 1 150px; max-width: 220px; background: var(--soft); border-radius: 10px; padding: 10px 14px;
           cursor: help; }
.sdm-num .v { font-size: 1.55rem; font-weight: 700; color: var(--teal); line-height: 1.15; }
.sdm-num.red .v { color: var(--red); }
.sdm-num.amber { background: var(--amber-bg); }
.sdm-num.amber .v { color: var(--amber); }
.sdm-num .l { font-size: .88rem; color: var(--ink); margin-top: .15rem; }
.sdm-num .h { font-size: .82rem; color: var(--muted); margin-top: .3rem; }
.sdm-pv { border: 1px solid var(--line); border-radius: 10px; padding: 12px 16px; background: #fff; margin: .4rem 0; }
.sdm-pv .hl { font-size: 1.2rem; font-weight: 700; line-height: 1.35; color: var(--ink); }
.sdm-pv .meta { font-size: .88rem; color: var(--muted); margin-top: .3rem; }
.sdm-pv .first { font-size: .98rem; color: var(--ink); margin-top: .2rem; }
[class*="st-key-sdmread_"] a { background: var(--teal); border-radius: 8px; padding: 6px 14px; width: fit-content; }
[class*="st-key-sdmread_"] a:hover { background: #18594A; }
[class*="st-key-sdmread_"] a * { color: #fff !important; font-weight: 600; }
</style>
"""
# Values in red: the shortfall and the money at risk, when there is one. Amber: no number to show.
RED = {"Days short", "Sales at risk"}
NOT_COMPUTED = "not computed"
FIRST = "First step"


def numbers_html(numbers: list[dict], *, show_hover: bool = False) -> str:
    """The tiles as one HTML block. The sentence behind each number is the title (hover); with
    show_hover=True it is also printed under the tile, for the one tile of a brief with no numbers."""
    tiles = []
    for n in numbers:
        cls = ("sdm-num amber" if n["value"] == NOT_COMPUTED else
               "sdm-num red" if n["label"] in RED else "sdm-num")
        under = f'<div class="h">{ui.esc(n["hover"])}</div>' if show_hover else ""
        tiles.append(f'<div class="{cls}" title="{ui.esc(n["hover"])}"><div class="v">{ui.esc(n["value"])}</div>'
                     f'<div class="l">{ui.esc(n["label"])}</div>{under}</div>')
    return f'<div class="sdm-nums">{"".join(tiles)}</div>'


def numbers_row(numbers: list[dict]) -> None:
    ui.html_block(CSS)
    ui.html_block(numbers_html(numbers, show_hover=len(numbers) == 1))


def preview_of(s: dict, alert: dict) -> dict:
    v = ui.view_of(s, alert)
    return brief.brief_preview(v, v["cards"], v["numbers"])


def render_preview(s: dict, alert: dict, *, key: str) -> None:
    """Headline with severity and date, the big numbers, the first option, and 'Read the full brief'."""
    pv = preview_of(s, alert)
    h = pv["headline"]
    ui.html_block(CSS)
    with st.container(key=f"sdmpreview_{key}_{s['story']}_{alert['alert_id']}"):
        ui.html_block(f'<div class="sdm-pv"><div class="hl" title="{ui.esc(h["long"])}">{ui.esc(h["text"])}</div>'
                      f'<div class="meta">{ui.severity_badge(h["severity"])} {ui.esc(h["date"])}</div>'
                      f'{numbers_html(pv["numbers"], show_hover=len(pv["numbers"]) == 1)}'
                      + (f'<div class="first"><b>{FIRST}:</b> {ui.esc(pv["first_option"])}</div>'
                         if pv["first_option"] else "") + "</div>")
    # A button, not a plain link (section 8): the page link styled by its container key.
    with st.container(key=f"sdmread_{key}_{s['story']}_{alert['alert_id']}"):
        st.page_link(ui.PAGES["brief"], label="Read the full brief",
                     query_params={"story": s["story"], "alert": alert["alert_id"]})
