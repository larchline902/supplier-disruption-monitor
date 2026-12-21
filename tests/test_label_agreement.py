"""Tests for the label-check helpers in eval/label_agreement.py."""
import pytest

from eval.label_agreement import differing, disagreement_score, kappa
from sdm.corpus import Labels


def lab(**kw) -> Labels:
    base = dict(is_relevant=True, event_type="logistics", severity=2, supplier_ids=["S21"], site_ids=[],
                lane_ids=["L1", "L2"], commodities=[], disruption_id="D4", signal_stage="early")
    return Labels(**(base | kw))


def test_differing_treats_lists_as_sets():
    assert differing(lab(), lab(lane_ids=["L2", "L1"])) == []
    assert differing(lab(), lab(severity=3, signal_stage="confirmation")) == ["severity", "signal_stage"]
    assert differing(lab(), lab(supplier_ids=[])) == ["supplier_ids"]


def test_disagreement_score_weighs_severity_gap():
    assert disagreement_score(lab(), lab()) == 0
    assert disagreement_score(lab(), lab(severity=3)) == 1
    assert disagreement_score(lab(), lab(severity=4)) == 2
    irrelevant = Labels(is_relevant=False, disruption_id="D4", signal_stage="early")
    assert disagreement_score(lab(), irrelevant) == 5  # relevance, type, severity, suppliers, lanes


def test_kappa():
    assert kappa([(True, True), (False, False)]) == 1.0
    assert kappa([(True, False), (False, True)]) == -1.0
    assert kappa([(True, True), (True, True)]) is None  # no variation, kappa undefined
    assert kappa([]) is None
    assert kappa([(True, True), (True, False), (False, False), (False, False)]) == pytest.approx(0.5)
