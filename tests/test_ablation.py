"""Tests for the ablation helpers that need no model."""
from eval.run_ablation import spread


def test_spread_picks_evenly_and_keeps_ends():
    ids = [f"A{i:02d}" for i in range(24)]
    picked = spread(ids, 20)
    assert len(picked) == 20 == len(set(picked))
    assert picked[0] == "A00" and picked[-1] == "A23"
    assert spread(ids[:5], 20) == ids[:5]
