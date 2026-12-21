"""Run it on new news (docs/ux-plan.md section 3): the one screen that needs an account with the AI
provider.

Without a key for the selected provider it shows the items the team ran live (data/runs/live/*) and
disables the form. With a key, the form runs `python -m sdm.cli run-item ...` in a
subprocess and renders what it wrote; the app process never imports sdm.agent, sdm.pipeline or
sdm.demo. The helpers are pure so tests can call them; the page body runs only when Streamlit
executes this file (it runs pages as "__main__").
"""
import os
import re
import subprocess
import sys
from datetime import date

import streamlit as st
from dotenv import load_dotenv

import render
import ui
from sdm import brief, inbox
from sdm import words as W
from sdm.corpus import MAX_SUMMARY_WORDS
from sdm.paths import ROOT
from sdm.providers import selected_provider

NEEDS = "Running new news needs an account with the AI provider."
HOW = ("Set the provider and its API key in the project's .env file, then restart the app. "
       "Each run is recorded so you can view it later without a key.")
STEPS = ("It goes through the same steps as the five stories: a first read, the stock and sales check, and a "
         "draft of what to do for a person to approve.")
TIMEOUT_S = 900


def has_key(env=None) -> bool:
    env = os.environ if env is None else env
    return bool((env.get(selected_provider(env).key_env) or "").strip())


def opening_line(key: bool, n_live: int) -> str:
    if key:
        return ("This laptop has an account with the AI provider, so the form below runs a news story you paste "
                "through the monitor.")
    if n_live == 1:
        return f"{NEEDS} This laptop has none, so here is the one item the team ran live."
    if n_live > 1:
        return f"{NEEDS} This laptop has none, so here are the {n_live} items the team ran live."
    return (f"{NEEDS} This laptop has none, so nothing can be run here, and the team has not run a live item "
            "yet. The form below shows what you would fill in.")


def form_problems(url: str, headline: str, day: date | None, summary: str) -> list[str]:
    """What is missing or wrong in the form, in words; [] when it can run."""
    out = []
    if not re.match(r"https?://\S+$", (url or "").strip()):
        out.append("Add the link to the news story (starting with http).")
    if not (headline or "").strip():
        out.append("Add the headline.")
    if day is None:
        out.append("Add the date of the news.")
    n = len((summary or "").split())
    if n == 0:
        out.append("Add a short summary in your own words.")
    elif n > MAX_SUMMARY_WORDS:
        out.append(f"The summary has {n} words; write at most {MAX_SUMMARY_WORDS}.")
    return out


def command(url: str, headline: str, day: date, summary: str) -> list[str]:
    return [sys.executable, "-m", "sdm.cli", "run-item", "--url", url.strip(), "--headline", headline.strip(),
            "--date", day.isoformat(), "--summary", " ".join(summary.split())]


def parse_output(stdout: str) -> dict:
    """The live item ID and run key from sdm run-item's output ('LV-001 added and run: ...')."""
    m = re.search(r"^(LV-\d{3}) added and run", stdout or "", re.M)
    if m:
        return {"added": True, "item": m.group(1), "run": f"live/{m.group(1)}"}
    return {"added": False, "item": None, "run": None}


def live_stories(stories: list[dict]) -> list[dict]:
    """The live stories, newest run first."""
    return sorted((s for s in stories if W.is_live(s["story"])), key=lambda s: s["run"], reverse=True)


def quiet_line(row: dict | None, reason: str) -> str:
    if row is None:
        return "No warning."
    text = f"No warning: {reason}" if reason else "No warning."
    return text


# Page

def _clear_caches() -> None:
    inbox.corpus_items.cache_clear()
    for loader in (ui.stories, ui.corpus, ui.items, ui.reasons):
        loader.clear()


def _show(s: dict) -> None:
    """One live story: each warning as a brief, or the item and the monitor's reason when it kept quiet."""
    if s["alerts"]:
        for a in s["alerts"]:
            render.render_brief(s, a, key=f"run-{s['run']}-{a['alert_id']}", inline=True)
        return
    rows = ui.items(s["run"])
    row = rows[0] if rows else None
    reason = brief.quiet_reason(ui.reasons(s["run"]).get(row["item_id"], ""), ui.company()) if row else ""
    if row is not None:
        ui.html_block(f'<div class="sdm-headline">{ui.esc(brief.plain_text(row["headline"], ui.company()))}</div>'
                      f'<div class="sdm-source">{ui.esc(row["outlet"])} · {ui.esc(brief.date_words(row["date"]))}'
                      f'</div>')
    ui.html_block(f'<p>{ui.esc(quiet_line(row, reason))}</p>')


def _form(disabled: bool) -> dict | None:
    """The four fields; returns the values when submitted with a key, else None."""
    with st.form("run_item", border=True):
        url = st.text_input("Link to the news story", placeholder="https://", disabled=disabled)
        headline = st.text_input("Headline", disabled=disabled)
        day = st.date_input("Date of the news", value=None, format="DD.MM.YYYY", disabled=disabled)
        summary = st.text_area(f"Summary in your own words, at most {MAX_SUMMARY_WORDS} words", disabled=disabled)
        go = st.form_submit_button("Run it", type="primary", disabled=disabled)
    if go and not disabled:
        return {"url": url, "headline": headline, "day": day, "summary": summary}
    return None


def _run(values: dict) -> None:
    problems = form_problems(values["url"], values["headline"], values["day"], values["summary"])
    if problems:
        ui.html_block('<div class="sdm-amber">' + " ".join(ui.esc(p) for p in problems) + "</div>")
        return
    cmd = command(values["url"], values["headline"], values["day"], values["summary"])
    with st.status("Running the news through the monitor", expanded=True) as status:
        st.write(STEPS)
        try:
            proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, encoding="utf-8", timeout=TIMEOUT_S,
                                  env={**os.environ, "PYTHONUTF8": "1", "PYDANTIC_AI_NO_BANNER": "1"})
            out, err, code = proc.stdout, proc.stderr, proc.returncode
        except (OSError, subprocess.TimeoutExpired) as e:
            out, err, code = "", str(e), -1
        parsed = parse_output(out)
        status.update(label="Done" if parsed["added"] else "It did not run",
                      state="complete" if parsed["added"] else "error", expanded=False)
    st.session_state["run_last"] = {**parsed, "stdout": out, "stderr": err, "code": code}
    _clear_caches()
    st.rerun()


def main() -> None:
    load_dotenv(ROOT / ".env")
    stories = live_stories(ui.stories())
    st.title("Run it on new news", anchor=False)
    try:
        provider = selected_provider()
        key = has_key()
        if key:
            st.caption(f"Provider: {provider.label}")
        elif provider.model:
            st.info(f"Set {provider.key_env} to run new articles with {provider.label}.")
    except ValueError as error:
        key = False
        st.error(str(error))
    ui.html_block(f'<p class="sdm-hero">{ui.esc(opening_line(key, len(stories)))}</p>')

    last = st.session_state.get("run_last")
    if key:
        values = _form(disabled=False)
        if values is not None:
            _run(values)
        if last:
            if last["added"]:
                st.subheader("Your news", anchor=False)
                mine = next((s for s in stories if s["run"] == last["run"]), None)
                if mine is not None:
                    _show(mine)
            else:
                ui.html_block('<div class="sdm-amber">The monitor did not add this news story. The reason is in '
                              'the Trace below.</div>')
            with st.expander("Trace"):
                st.code((last["stdout"] or "") + (last["stderr"] or ""), language=None)
        others = [s for s in stories if not last or s["run"] != last.get("run")]
        if others:
            st.subheader("Run live before", anchor=False)
            for s in others:
                _show(s)
    else:
        for s in stories:
            _show(s)
        st.subheader("The form, for a laptop with an account", anchor=False)
        ui.html_block(f'<p class="sdm-small">{ui.esc(STEPS)} {ui.esc(HOW)}</p>')
        _form(disabled=True)
    ui.marker("run")


if __name__ == "__main__":
    main()
