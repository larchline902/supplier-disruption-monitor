"""Supplier disruption monitor: the app (docs/ux-plan.md).

    uv run streamlit run app/app.py

Pages: / (Home), /story?story=D1, /brief?story=D1&alert=ALERT-0014, /quiet?story=D1, /run.
The URL is the single source of truth; every page reads st.query_params first and falls back
to Home. Everything is read from committed files, so no API key is needed.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="Supplier disruption monitor", page_icon=str(Path(__file__).resolve().parent / "static" / "mark-32.png"),
                   layout="wide", initial_sidebar_state="collapsed")

import ui  # noqa: E402

pages = [
    st.Page(ui.PAGES["home"], title="Home", url_path="", default=True),
    st.Page(ui.PAGES["story"], title="Story", url_path="story"),
    st.Page(ui.PAGES["brief"], title="What we should do", url_path="brief"),
    st.Page(ui.PAGES["quiet"], title="Quiet", url_path="quiet"),
    st.Page(ui.PAGES["run"], title="Run it on new news", url_path="run"),
]
page = st.navigation(pages, position="hidden")
ui.setup(current=page.url_path)
page.run()
ui.footer()
