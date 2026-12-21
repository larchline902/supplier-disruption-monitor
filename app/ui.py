"""Shared pieces of the app (docs/ux-plan.md section 5, part A): the CSS block, the header row,
the footer, the readiness marker for the capture scripts, URL helpers and cached loaders.

Everything here reads committed files through sdm.inbox and sdm.brief. Nothing imports
sdm.agent, sdm.pipeline or sdm.demo, and nothing loads a model.
"""
import html
from pathlib import Path

import streamlit as st

from sdm import brief, inbox
from sdm import words as W
from sdm.company import default_company

APP = Path(__file__).resolve().parent
# The mark (docs/ux-plan.md section 9, item 2): a filled teal dot inside an open ring, the ring broken
# at the top right, a signal being watched. The same drawing is app/static/mark.svg (a test keeps the
# two equal) and, as a 32px PNG, the favicon.
MARK_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" '
            'focusable="false"><path d="M20.46 8.92A9 9 0 1 1 13.56 3.14" fill="none" stroke="#1F6F5C" '
            'stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="12" r="3.5" fill="#1F6F5C"/></svg>')
FAVICON = APP / "static" / "mark-32.png"
PAGES = {"home": "views/home.py", "story": "views/story.py", "brief": "views/brief.py",
         "quiet": "views/quiet.py", "run": "views/run.py"}

CSS = """
<style>
:root { --ink:#1B2633; --muted:#5B6B7B; --line:#DCE3EA; --soft:#F3F6F9; --teal:#1F6F5C; --amber:#B7791F;
        --amber-bg:#FFF6E5; --red:#C2402D; }
[data-testid="stSidebar"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] { display:none; }
/* v4 type (docs/ux-plan.md section 9, item 3): Instrument Sans (OFL, app/static/fonts) for headings, headlines,
   big numbers and the wordmark, all bold, so one weight is bundled; served locally by Streamlit's static
   serving; body text stays in Streamlit's face. */
@font-face { font-family: "Instrument Sans"; font-weight: 700; font-style: normal; font-display: swap;
             src: url("/app/static/fonts/InstrumentSans-Bold.ttf") format("truetype"); }
:root { --display: "Instrument Sans", -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, .sdm-brand, .sdm-home-hero .lead,
.sdm-home-h, .sdm-home-card .title, .sdm-headline, .sdm-b-headline, .sdm-b-h, .sdm-pv .hl,
.sdm-tile .big, .sdm-num .v, .sdm-home-card .num .v { font-family: var(--display) !important; letter-spacing: -0.01em; }
.sdm-tile .big, .sdm-num .v, .sdm-home-card .num .v, .sdm-home-tiles .big, table { font-variant-numeric: tabular-nums; }
/* v4 rhythm and hover (item 5): an 8px grid; cards and tiles with a hairline that darkens on hover and a
   1px lift; links underline on hover; visible focus rings; the decision buttons told apart. */
:root { --s1: 8px; --s2: 16px; --s3: 24px; --s4: 32px; --line-strong: #B4C0CC; }
.sdm-tile, .sdm-num, .sdm-pv, .sdm-home-step, .sdm-card, [class*="st-key-home_card_"] {
    border: 1px solid var(--line); transition: border-color .15s ease, transform .15s ease; }
.sdm-tile:hover, .sdm-num:hover, .sdm-pv:hover, .sdm-home-step:hover, .sdm-card:hover,
[class*="st-key-home_card_"]:hover { border-color: var(--line-strong); transform: translateY(-1px); }
/* An option already sits in a bordered container, so the container takes the hover, not a second box. */
div[class*="st-key-sdmopt_"] { transition: border-color .15s ease; }
div[class*="st-key-sdmopt_"]:hover { border-color: var(--line-strong); }
.sdm-tile, .sdm-card, .sdm-home-step { padding: var(--s2); }
.sdm-num { padding: var(--s1) var(--s2); }
.sdm-pv { padding: var(--s2); }
.sdm-b-opt { padding: 0 0 var(--s1); }
[data-testid="stMain"] a:hover, [data-testid="stMain"] [data-testid="stPageLink"] a:hover p { text-decoration: underline; }
[class*="st-key-home_go_"] a:hover p, [class*="st-key-sdmread_"] a:hover p, [class*="st-key-sdmnav"] a:hover p,
[class*="st-key-home_go_"] a:hover, [class*="st-key-sdmread_"] a:hover { text-decoration: none; }
[class*="st-key-sdmnav_"] [data-testid="stPageLink"] a:hover { border-bottom-color: var(--line-strong); }
a:focus-visible, button:focus-visible, summary:focus-visible, input:focus-visible, [tabindex]:focus-visible,
[role="tab"]:focus-visible, [role="slider"]:focus-visible { outline: 2px solid var(--teal) !important; outline-offset: 2px; }
[data-testid="stBaseButton-secondary"] { background: #fff; border: 1px solid var(--teal); color: var(--teal); }
[data-testid="stBaseButton-secondary"]:hover { background: #E8F3EF; border-color: var(--teal); color: var(--teal); }
/* The big number of every story card on one baseline: titles and the who-and-when line keep two lines' room. */
.sdm-home-card .title { min-height: calc(2 * 1.3em); }
.sdm-home-card .meta { line-height: 1.6; min-height: calc(2 * 1.6em); }
/* The glyph of a shock kind (item 4), next to the words. */
.sdm-mark { display: inline-block; vertical-align: -3px; margin-right: 6px; color: var(--ink); flex: none; }
/* v4 chrome (docs/ux-plan.md section 9, item 1): Streamlit's own header, toolbar, menu and Deploy
   button hidden; the page's header row is a sticky bar with a hairline under it. */
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stMainMenu"],
#MainMenu, .stAppDeployButton, [data-testid="stAppDeployButton"] { display: none !important; }
.block-container { padding-top: .5rem; max-width: 1180px; }
/* The bar sits in a wrapper only as tall as itself, so the wrapper is what sticks. */
[data-testid="stLayoutWrapper"]:has(> .st-key-sdm_bar) { position: sticky; top: 0; z-index: 990; background: #fff; }
.st-key-sdm_bar { flex-wrap: nowrap !important; background: #fff; border-bottom: 1px solid var(--line);
                  padding: 6px 0 0; margin-bottom: 8px; }
.st-key-sdm_bar > .stElementContainer { flex: 1 1 auto; width: auto !important; min-width: 0; }
.st-key-sdm_bar { align-items: flex-end !important; }
/* The wordmark is padded so its text shares a baseline with the links (measured in the browser). */
.st-key-sdm_bar .sdm-brand { padding: 10px 0 6px; line-height: 28px; display: flex; align-items: center; gap: 8px; }
.sdm-brand svg { flex: none; }
.st-key-sdm_bar > .stElementContainer [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
[class*="st-key-sdmnav"] [data-testid="stPageLink"] a { background: transparent !important; border-radius: 0;
    padding: 6px 2px 8px; border-bottom: 2px solid transparent; }
[class*="st-key-sdmnavon_"] [data-testid="stPageLink"] a { border-bottom-color: var(--teal); }
[class*="st-key-sdmnavon_"] [data-testid="stPageLink"] a p { font-weight: 600; }
[data-testid="stMain"] h1 { font-size: 2.0rem; line-height: 1.2; margin-bottom: .3rem; }
[data-testid="stMain"] h2 { font-size: 1.35rem; margin-top: 1.2rem; }
[data-testid="stMain"] h3 { font-size: 1.1rem; }
.sdm-brand { font-weight: 700; color: var(--ink); font-size: 1.05rem; }
.sdm-hero { font-size: 1.05rem; line-height: 1.55; color: var(--ink); max-width: 860px; }
.sdm-hero p { margin: .35rem 0; }
.sdm-hero .lead { font-size: 1.6rem; font-weight: 700; line-height: 1.25; margin-bottom: .6rem; }
.sdm-tile { background: var(--soft); border-radius: 10px; padding: 14px 16px; height: 100%; }
.sdm-tile .big { font-size: 1.9rem; font-weight: 700; color: var(--teal); line-height: 1.1; }
.sdm-tile .label { font-size: .95rem; color: var(--ink); margin-top: .2rem; }
.sdm-tile .sub { font-size: .82rem; color: var(--muted); margin-top: .3rem; }
.sdm-card { border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px; background: #fff; }
.sdm-card .title { font-weight: 700; font-size: 1.05rem; color: var(--ink); }
.sdm-card .meta { font-size: .85rem; color: var(--muted); margin: .2rem 0 .4rem; }
.sdm-card .outcome { font-size: .95rem; color: var(--ink); margin-top: .35rem; }
.sdm-badge { display:inline-block; font-size:.78rem; font-weight:600; padding:2px 8px; border-radius:999px;
             color:#fff; margin-right:6px; vertical-align: middle; }
.sdm-status { display:inline-block; font-size:.78rem; font-weight:600; padding:2px 8px; border-radius:999px;
              background: var(--soft); color: var(--ink); margin-right:6px; }
.sdm-headline { font-size: 1.35rem; font-weight: 700; line-height: 1.35; color: var(--ink); }
.sdm-source { font-size: .88rem; color: var(--muted); margin-top: .25rem; }
.sdm-amber { background: var(--amber-bg); border-left: 0; border-radius: 8px; padding: 10px 14px; color: #5C3D0A; }
.sdm-quote { background: var(--soft); border-radius: 8px; padding: 8px 12px; font-size: .9rem; color: var(--ink);
             margin: .25rem 0 .5rem; }
.sdm-approve { background: #E8F3EF; border-radius: 8px; padding: 10px 14px; color: #12473A; }
.sdm-footer { font-size: .82rem; color: var(--muted); border-top: 1px solid var(--line); margin-top: 2rem;
              padding-top: .8rem; }
.sdm-legend { font-size: .85rem; color: var(--muted); }
.sdm-legend span { margin-right: 18px; }
.sdm-small { font-size: .85rem; color: var(--muted); }
</style>
"""


# The four links of the header bar: page, label, query parameters, and the url paths that mark it as
# the current page (a brief belongs to its story, so it marks "Stories").
NAV = [("home", "Home", None, ("",)), ("story", "Stories", {"story": "D1"}, ("story", "brief")),
       ("quiet", "Quiet", None, ("quiet",)), ("run", "Run it on new news", None, ("run",))]


def nav_items(current: str | None) -> list[tuple[str, str, dict | None, str]]:
    """The header links with their container keys; the current page's key starts with sdmnavon_,
    which the CSS underlines in teal (Streamlit marks the active link only with a generated class)."""
    return [(page, label, params, f"sdmnav{'on' if current in paths else ''}_{page}")
            for page, label, params, paths in NAV]


def setup(title: str = "Supplier disruption monitor", current: str | None = None) -> None:
    """CSS and the header bar: the wordmark on the left, the four page links on the right, the
    current page underlined. current is the url path of the page being run. Called once per run by app.py."""
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="sdm_bar", horizontal=True, vertical_alignment="center", gap="medium"):
        st.markdown(f'<div class="sdm-brand">{MARK_SVG}<span>{html.escape(title)}</span></div>', unsafe_allow_html=True)
        with st.container(key="sdm_nav", horizontal=True, horizontal_alignment="right", width="content", gap="medium"):
            for page, label, params, key in nav_items(current):
                with st.container(key=key, width="content"):
                    st.page_link(PAGES[page], label=label, query_params=params)


def footer() -> None:
    st.markdown(f'<div class="sdm-footer">{html.escape(W.FOOTER)}</div>', unsafe_allow_html=True)


def marker(screen: str, **attrs: str) -> None:
    """Readiness marker the capture scripts wait for: <div data-sdm-screen="brief" ...>."""
    extra = "".join(f' data-sdm-{k}="{html.escape(str(v))}"' for k, v in attrs.items())
    st.markdown(f'<div data-sdm-screen="{screen}"{extra}></div>', unsafe_allow_html=True)


def param(name: str, default: str | None = None) -> str | None:
    value = st.query_params.get(name)
    return value if value else default


def html_block(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def severity_badge(severity: int) -> str:
    return (f'<span class="sdm-badge" style="background:{W.SEVERITY_COLOUR[severity]}">'
            f'{esc(W.SEVERITY[severity])}</span>')


# Cached loaders: committed files never change while the app runs. Decisions are read uncached.

@st.cache_data(show_spinner=False)
def stories() -> list[dict]:
    return inbox.story_index()


def story(story_id: str | None) -> dict | None:
    for s in stories():
        if s["story"] == story_id:
            return s
    return None


@st.cache_resource(show_spinner=False)
def company():
    return default_company()


@st.cache_data(show_spinner=False)
def corpus() -> dict[str, dict]:
    return inbox.corpus_items()


@st.cache_data(show_spinner=False)
def tiles() -> dict:
    return inbox.tile_numbers()


@st.cache_data(show_spinner=False)
def how_well() -> dict:
    return inbox.how_well()


@st.cache_data(show_spinner=False)
def robustness() -> dict:
    return inbox.robustness()


@st.cache_data(show_spinner=False)
def items(run: str) -> list[dict]:
    return inbox.items_with_headlines(run)


@st.cache_data(show_spinner=False)
def reasons(run: str) -> dict[str, str]:
    return inbox.quiet_reasons(run)


@st.cache_data(show_spinner=False)
def attacks() -> list[dict]:
    return inbox.adversarial_rows()


@st.cache_data(show_spinner=False)
def lookalikes() -> dict[str, str]:
    return inbox.lookalike_of()


def run_key(run: str) -> str:
    """The decision key of a run folder, as sdm.inbox.run_key gives it ('data/runs/dev')."""
    return inbox.run_key(inbox.run_folder(run) / "alerts.jsonl")


def decisions(run: str) -> dict:
    return inbox.latest_decisions(run_key(run))


def alert_of(s: dict, alert_id: str | None) -> dict | None:
    return next((a for a in s["alerts"] if a["alert_id"] == alert_id), None)


def case_alerts(s: dict, alert: dict) -> list[dict]:
    """The other warnings of the same case, for the estimate lines; the story's when no case has it."""
    case = next((c for c in s["cases"] if alert["alert_id"] in c["alert_ids"]), None)
    ids = set(case["alert_ids"]) if case else {a["alert_id"] for a in s["alerts"]}
    return [a for a in s["alerts"] if a["alert_id"] in ids]


def view_of(s: dict, alert: dict) -> dict:
    item = corpus().get(alert["item_id"], {})
    return brief.brief_view(alert, item, case_alerts(s, alert), company())
