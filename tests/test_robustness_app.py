"""The robustness sentences on Home (docs/robustness-plan.md section 4): numbers read from the result
files, and left out when a file is missing. Offline."""
import json
import re
import sys

from sdm import brief, inbox
from sdm.paths import ROOT

sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "app" / "views"))

import home  # noqa: E402

BANNED = re.compile(r"\b(fabs?|sites?|alerts?|outages?|triage|exposure)\b", re.IGNORECASE)


def write_results(tmp_path, monkeypatch, blind=True, para=True, run=True):
    results, data = tmp_path / "results", tmp_path / "data"
    results.mkdir()
    (data / "runs" / "blind").mkdir(parents=True)
    (data / "corpus").mkdir()
    if blind:
        (results / "blind.json").write_text(json.dumps({
            "meta": {"items": 65}, "full": {"alerts": 3, "metrics": {"alerting": {"false_alarms": {"count": 0}}}}}))
    if para:
        cells = {f"{p} {v} {s}": {"agreement": {"same": same, "items": n}}
                 for (p, v, s, same, n) in [("full", "a", "dev", 70, 72), ("full", "b", "dev", 68, 72),
                                             ("full", "a", "test", 100, 101), ("full", "b", "test", 99, 101),
                                             ("minimal", "a", "dev", 1, 72)]}
        (results / "paraphrase.json").write_text(json.dumps({"cells": cells}))
    (data / "corpus" / "blind.jsonl").write_text("".join(json.dumps({"id": i, "disruption_id": d}) + "\n" for i, d in
                                                         [("D6-001", "D6"), ("D7-001", "D7"), ("BX-001", "distractor")]))
    if run:
        (data / "runs" / "blind" / "results.jsonl").write_text("".join(
            json.dumps({"result": {"item_id": i, "triage": {"is_relevant": r}}}) + "\n"
            for i, r in [("D6-001", False), ("D7-001", True), ("BX-001", True)]))
    monkeypatch.setattr(inbox, "RESULTS_DIR", results)
    monkeypatch.setattr(inbox, "DATA_DIR", data)


def test_numbers_equal_the_file_values(tmp_path, monkeypatch):
    write_results(tmp_path, monkeypatch)
    r = inbox.robustness()
    assert r["blind"] == {"items": 65, "warnings": 3, "false_alarms": 0, "threads": 2, "found": 1}
    assert r["paraphrase"] == {"same": 337, "items": 346}  # the full prompt only, both variants and splits
    lines = home.robustness_lines(r)
    assert lines == ["On 65 fresh news stories from autumn 2025, never seen before: 3 warnings, 0 false alarms, "
                     "1 of 2 port disruptions noticed.",
                     "Rewritten in new words, 337 of 346 stories got the same decision."]
    for line in lines:
        assert not brief.CODE_RE.search(line) and not BANNED.search(line) and "—" not in line


def test_missing_files_leave_the_sentences_out(tmp_path, monkeypatch):
    write_results(tmp_path, monkeypatch, blind=False, para=False)
    assert inbox.robustness() == {"blind": None, "paraphrase": None}
    assert home.robustness_lines(inbox.robustness()) == []


def test_without_the_run_folder_the_found_clause_is_left_out(tmp_path, monkeypatch):
    write_results(tmp_path, monkeypatch, para=False, run=False)
    r = inbox.robustness()
    assert r["blind"]["found"] is None and r["paraphrase"] is None
    assert home.robustness_lines(r) == ["On 65 fresh news stories from autumn 2025, never seen before: 3 warnings, "
                                        "0 false alarms."]


def test_the_live_week_adds_its_sentence_from_the_file():
    r = inbox.robustness()
    summary = json.loads((inbox.RESULTS_DIR / "live_week.json").read_text(encoding="utf-8"))["summary"]
    assert r["live"] == {"items": summary["ran"], "found": summary["relevant_found"], "relevant": summary["relevant"],
                         "warnings": summary["warnings"], "false_alarms": summary["false_alarms"]}
    line = home.robustness_lines({"live": r["live"]})[0]
    assert line == ("Run live on 7 real news stories from November 2026: 5 of 5 that matter to us recognised, "
                    "0 warnings, 0 false alarms.")
    assert not brief.CODE_RE.search(line) and "\u2014" not in line


def test_the_committed_state_matches_what_the_app_shows():
    r = inbox.robustness()
    for name, key in (("blind.json", "blind"), ("paraphrase.json", "paraphrase")):
        assert (r[key] is None) == (not (inbox.RESULTS_DIR / name).exists())
