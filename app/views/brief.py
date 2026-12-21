"""The Brief screen: one warning on its own page (docs/ux-plan.md sections 3 and 8, Brief): show first,
explain on click; app/render.py draws it.

URL: /brief?story=D1&alert=ALERT-0014 (alert IDs restart per run, so the story is always given).
A missing or unknown story or warning falls back to Home.
"""
import streamlit as st

import render
import ui

story_id, alert_id = ui.param("story"), ui.param("alert")
s = ui.story(story_id)
alert = ui.alert_of(s, alert_id) if s else None
if alert is None:
    st.switch_page(ui.PAGES["home"])

back = {"story": story_id, "alert": alert_id}
if ui.param("reviewer"):
    back["reviewer"] = ui.param("reviewer")
st.page_link(ui.PAGES["story"], label="Back to the story", icon=":material/arrow_back:", query_params=back)
render.render_brief(s, alert, key="brief")
ui.marker("brief", story=story_id, alert=alert_id)
