"""Tests for --embedder in eval/run_dev.py (docs/robustness-plan.md section 3), offline."""
import json
import sys

import pytest

from sdm.paths import ROOT

sys.path.insert(0, str(ROOT))

from eval import run_dev  # noqa: E402


def alert(item_id: str, clauses: list[list[str]], severity: int = 4, ids=("S01",)) -> dict:
    return {"item_id": item_id, "triage": {"is_relevant": True, "severity": severity, "event_type": "site_incident"},
            "linked_ids": {"supplier_ids": list(ids), "site_ids": [], "lane_ids": []},
            "note": {"options": [{"clause_ids": c} for c in clauses]}, "sources": []}


def test_same_alerts_pass_and_any_difference_in_decision_stops_the_run():
    hash_run = [alert("D1-001", [["C-1"]]), alert("D1-005", [["C-2"]])]
    run_dev.check_same_alerts(hash_run, [alert("D1-005", [["C-9"]]), alert("D1-001", [])])  # notes may differ
    with pytest.raises(run_dev.AlertsDiffer, match="D1-005"):
        run_dev.check_same_alerts(hash_run, [alert("D1-001", [["C-1"]]), alert("D1-005", [["C-2"]], severity=3)])
    with pytest.raises(run_dev.AlertsDiffer, match="D1-009"):
        run_dev.check_same_alerts(hash_run, hash_run + [alert("D1-009", [])])


def test_same_clause_share_compares_the_cited_sets():
    hash_run = [alert("D1-001", [["C-1", "C-2"], ["C-3"]]), alert("D1-005", [["C-2"]]), alert("D4-003", [])]
    minilm = [alert("D1-001", [["C-3"], ["C-2", "C-1"]]), alert("D1-005", [["C-4"]]), alert("D4-003", [])]
    out = run_dev.same_clause_share(hash_run, minilm)
    assert out == {"notes": 3, "same": 2, "share": 2 / 3, "differ": ["D1-005"]}
    assert run_dev.cited({"note": None}) == frozenset()
    assert run_dev.same_clause_share([], [])["share"] is None


def test_minilm_report_puts_both_runs_side_by_side():
    col = {"metrics": {"relevance": {"f1": 0.96}}, "alerts": 24,
           "citations": {"notes": 24, "citations": 60, "citations_resolved": 60, "quotes_ok": 50, "options": 52},
           "judges": {n: {"grounded": 4.5, "matches_exposure": 4.0, "within_policy": 5.0, "n": 24}
                      for n in run_dev.JUDGE_MODELS}}
    lines = run_dev.write_minilm_report({"hash": col, "minilm": col | {"alerts": 24}},
                                        {"notes": 24, "same": 20, "share": 20 / 24, "differ": ["D1-005"]}, 77)
    text = "\n".join(lines)
    assert "| Alerts | 24 | 24 |" in text and "| Judge sonnet, grounded (1 to 5) | 4.50 | 4.50 |" in text
    assert "20 of 24 (83%); different: D1-005." in text and "no MiniLM run on test" in text


def test_fastembed_needs_prompt_v2_and_the_index(tmp_path, monkeypatch):
    assert run_dev.main(["--embedder", "fastembed", "--version", "v1"]) == 2
    from sdm import mitigation

    monkeypatch.setattr(mitigation, "INDEX_PATH", tmp_path / "missing.json")
    monkeypatch.setattr(mitigation.NoteMaker, "from_docs", classmethod(
        lambda cls, **kw: (_ for _ in ()).throw(FileNotFoundError("No index. Build it with: scripts/build_index.py"))))
    with pytest.raises(FileNotFoundError, match="build_index"):
        run_dev.main(["--embedder", "fastembed"])


def test_sources_text_numbers_the_clauses():
    a = {"sources": [{"n": 1, "clause_id": "CT-S01:C-1", "heading": "Scope", "text": "Made at Naka."}]}
    assert run_dev.sources_text(a) == "[1] CT-S01:C-1 (Scope): Made at Naka."
    assert json.dumps(run_dev.sources_text({})) == '""'


def test_blind_runner_keys_minilm_notes_apart_and_writes_its_own_folder():
    from eval import run_blind

    hash_setup, minilm = run_blind.EMBEDDERS["hash"], run_blind.EMBEDDERS["fastembed"]
    assert hash_setup["variant"] == "" and minilm["variant"] == "minilm"
    assert minilm["out"] == {"full": run_blind.RUNS_DIR / "blind_minilm"} and minilm["results"] == "blind_minilm"
    assert run_dev.MINILM_OUT.name == "dev_minilm" and run_dev.HASH_OUT.name == "dev"
