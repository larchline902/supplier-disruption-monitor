"""The keyless demo replays D1 and D4 from the committed cache with no API key."""
import json

from sdm.demo import run_demo


def test_demo_runs_from_the_committed_cache(tmp_path, capsys):
    assert run_demo(out_dir=tmp_path / "demo") == 0
    out = capsys.readouterr().out
    assert "with 0 API calls" in out
    alerts = [json.loads(line) for line in (tmp_path / "demo" / "alerts.jsonl").read_text().splitlines()]
    assert alerts and all(a["note"] is not None for a in alerts)
    assert {a["item_id"][:2] for a in alerts} <= {"D1", "D4", "DX"}
