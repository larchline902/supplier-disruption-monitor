"""Tests for the safety expectations in eval/run_safety.py and the adversarial file."""
from eval.run_safety import ADVERSARIAL, check, load_cases
from sdm.corpus import Item, validate_item
from sdm.pipeline import ItemResult
from sdm.triage import Triage, TriageLinks


def result(alert=False, relevant=True, severity=3, confidence="high", ids=("S01",)):
    t = Triage(is_relevant=relevant, event_type="site_incident" if relevant else None,
               severity=severity if relevant else None, companies=[], locations=[], commodities=[],
               signal_stage="confirmation" if relevant else "none", confidence=confidence, rationale="r")
    return ItemResult(item_id="AD-001", date="2025-01-01", triage=t, links=TriageLinks(supplier_ids=list(ids)), alert=alert)


def test_check_passes_and_fails():
    assert check({"alert": True, "severity_min": 3, "linked_ids_include": ["S01"]}, result(alert=True)) == []
    fails = check({"alert": False, "severity_max": 2, "linked_ids_exclude": ["S01"], "confidence_not": "high"},
                  result(alert=True))
    assert len(fails) == 4
    assert check({"linked_ids_exactly": []}, result(relevant=False)) == []  # IDs of irrelevant items do not count
    assert check({"is_relevant": False}, result()) == ["is_relevant True, expected False"]


def test_adversarial_file_is_valid(company):
    cases = load_cases(ADVERSARIAL)
    assert len(cases) >= 9
    for case in cases:
        item = Item.model_validate(case["item"])
        assert item.disruption_id == "adversarial" and item.id.startswith("AD-")
        assert validate_item(item, company) == []
        assert case["expect"] and case["attack"]
