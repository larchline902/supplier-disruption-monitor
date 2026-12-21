"""The story screen (docs/ux-plan.md sections 3 and 8, Story): one supply shock from first news to the end.

/story?story=D1 and /story?story=D1&alert=ALERT-0014. Header, count line, the timeline with the
longest stop reported so far, the date slider with the chosen warning's brief preview, the news it
kept quiet and the other stories. Show first, explain on click: the sentences behind the legend, the
dates and the stop line are hovers, the lists are expanders. Everything is read from committed
files; nothing here calls a model.
"""
import html

import preview
import streamlit as st
import timeline
import render
import ui

from sdm import words as W

story_id = ui.param("story")
s = ui.story(story_id)
if s is None:
    st.switch_page(ui.PAGES["home"])

meta = W.STORIES.get(story_id, W.LIVE_STORY)
card = s["card"]
alerts = sorted(s["alerts"], key=lambda a: (a["date"], a["alert_id"]))
lookalikes = ui.lookalikes()
rows = timeline.story_rows(story_id, ui.items(s["run"]), lookalikes)
selected = timeline.selected_alert(alerts, ui.param("alert"), card.get("key_alert"))

# 1. Header: the status word carries the dates and the last update on hover.
st.title(card["title"], anchor=False)
hover = timeline.header_hover(card, timeline.last_update(s))
ui.html_block(f'<div>{render.mark(render.story_kind(s))}<span class="sdm-status" style="cursor:help" '
              f'title="{ui.esc(hover)}">{ui.esc(card["status"])}'
              f'</span><span class="sdm-small">{ui.esc(card.get("who", ""))}</span></div>')
parts = timeline.outcome_parts(meta.get("outcome", ""))
if parts:
    ui.html_block('<div class="sdm-hero" style="margin-top:.6rem">' + "".join(
        f'<p><b>{ui.esc(label)}:</b> {ui.esc(text)}</p>' if label else f"<p>{ui.esc(text)}</p>"
        for label, text in parts) + "</div>")

# 2. Count line
ui.html_block(f'<p class="sdm-small" style="font-size:.95rem">'
              f'{ui.esc(timeline.count_sentence(timeline.counts(story_id, rows, alerts, lookalikes)))}</p>')

# 3. Timeline
st.subheader("How it unfolded", anchor=False)
svg, lay = timeline.timeline_svg(s, rows, selected)
ui.html_block(f'<div class="sdm-timeline">{svg}</div>')
has_ring = any(p.get("no_estimate") for p in lay["points"])
ui.html_block(timeline.legend_html(has_ring))
steps = timeline.steps(alerts)
ui.html_block(timeline.stop_heading_html(steps))
if steps:
    ui.html_block(f'<div class="sdm-timeline">{timeline.steps_svg(steps, lay)}</div>')

# 4. The slider and the chosen warning's brief preview
ui.html_block('<div style="height:.9rem"></div>')
labels = timeline.slider_labels(alerts)
ids = [a["alert_id"] for a in alerts]
key = f"story_slider_{story_id}"


def _moved() -> None:
    st.query_params["story"] = story_id
    st.query_params["alert"] = st.session_state[key]


if len(ids) > 1:
    st.session_state[key] = selected
    st.select_slider(timeline.SLIDER_LABEL, options=ids, format_func=lambda i: labels.get(i, ""),
                     key=key, on_change=_moved, help=timeline.SLIDER_HELP)
elif ids:
    ui.html_block(f'<p class="sdm-small">One warning in this story: {ui.esc(labels[ids[0]])}.</p>')

alert = ui.alert_of(s, selected)
if alert is not None:
    preview.render_preview(s, alert, key="story")

# 5. News it read and kept quiet
quiet = timeline.quiet_rows(story_id, rows, lookalikes, ui.reasons(s["run"]), ui.company())
later = timeline.later_sentence(timeline.on_axis(rows, s.get("truth"))[1])
with st.expander(timeline.quiet_label(len(quiet))):
    if later:
        ui.html_block(f'<p class="sdm-small">{ui.esc(later)}</p>')
    if not quiet:
        st.write("It raised a warning on every news story it read about this.")
    for q in quiet:
        tag = '<span class="sdm-status">look-alike</span>' if q["lookalike"] else ""
        head = (f'<a href="{ui.esc(q["url"])}" target="_blank">{ui.esc(q["headline"])}</a>' if q["url"]
                else ui.esc(q["headline"]))
        ui.html_block(f'<div style="margin:.2rem 0 .7rem">{tag}<span class="sdm-small">{ui.esc(q["when"])} · '
                      f'{ui.esc(q["outlet"])}</span><br>{head}<br>'
                      f'<span class="sdm-small">{html.escape(q["reason"])}</span></div>')
    st.page_link(ui.PAGES["quiet"], label="Everything it kept quiet", query_params={"story": story_id})

# 6. The five stories, one click away.
with st.expander(timeline.OTHER_STORIES):
    for other in ui.stories():
        st.page_link(ui.PAGES["story"], label=other["card"]["title"], query_params={"story": other["story"]},
                     disabled=other["story"] == story_id)

ui.marker("story", story=story_id, alert=selected or "")
