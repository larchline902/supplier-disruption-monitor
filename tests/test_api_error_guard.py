"""A record run that hit a model API error writes nothing (eval/run_dev.py api_error_items)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.run_dev import api_error_items, stop_on_api_errors  # noqa: E402


def _results(tmp_path: Path, rows: list[dict]) -> Path:
    out = tmp_path / "run"
    out.mkdir()
    (out / "results.jsonl").write_text("".join(json.dumps({"result": r}) + "\n" for r in rows), encoding="utf-8")
    return out


def _row(item_id: str, triage_error=None, flags=None, note_error=None) -> dict:
    return {"item_id": item_id, "triage": {"is_relevant": False, "error": triage_error},
            "assessment": {"flags": flags or []} if flags is not None else None,
            "note": {"error": note_error} if note_error is not None else None}


def test_api_errors_in_triage_exposure_and_note_are_found(tmp_path):
    out = _results(tmp_path, [
        _row("D6-001", triage_error="model API error (status_code: 401, invalid x-api-key)"),
        _row("D6-002", flags=["Model API error (status 500). Retry later or review by hand."]),
        _row("D6-003", note_error="model API error (status_code: 429)"),
        _row("D6-004"),
        _row("D6-005", triage_error="budget tripped", flags=["Stock not found for PT99"]),
    ])
    assert api_error_items(out) == ["D6-001", "D6-002", "D6-003"]


def test_clean_run_is_not_stopped(tmp_path, capsys):
    out = _results(tmp_path, [_row("D6-001"), _row("D6-002", triage_error="invalid output")])
    assert api_error_items(out) == []
    assert stop_on_api_errors(out, "the blind run") is False
    assert capsys.readouterr().out == ""


def test_failed_run_is_stopped_with_a_message(tmp_path, capsys):
    out = _results(tmp_path, [_row("D6-001", triage_error="model API error (401)"), _row("D6-002")])
    assert stop_on_api_errors(out, "the blind run (full)") is True
    text = capsys.readouterr().out
    assert "1 items of the blind run (full) hit a model API error" in text and "D6-001" in text
    assert "nothing written" in text
