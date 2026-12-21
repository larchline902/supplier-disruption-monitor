"""Tests for the blind-window label check (eval/blind_labels.py), offline."""
import sys
from datetime import date

import pytest

from sdm.corpus import Item
from sdm.paths import ROOT

sys.path.insert(0, str(ROOT))

from eval import blind_labels  # noqa: E402

PORT = {"is_relevant": True, "event_type": "logistics", "severity": 2, "supplier_ids": [], "site_ids": [],
        "lane_ids": ["L1"], "commodities": [], "disruption_id": "D6", "signal_stage": "confirmation"}
NOT = {"is_relevant": False, "event_type": None, "severity": None, "supplier_ids": [], "site_ids": [], "lane_ids": [],
       "commodities": [], "disruption_id": "distractor", "signal_stage": "none"}


def items() -> list[Item]:
    return [Item(id="D6-001", date=date(2025, 7, 29), source="W", url="https://x.example/1", headline="Ningbo shut",
                 summary="s", disruption_id="D6", notes="search only"),
            Item(id="BX-001", date=date(2025, 10, 4), source="W", url="https://x.example/2", headline="Nexperia",
                 summary="s", disruption_id="distractor")]


def rows(decided=True):
    return [{"id": "D6-001", "draft": PORT, "check": PORT | {"severity": 3},
             "decided": PORT if decided else None, "reason": "Rule 5: inside cover."},
            {"id": "BX-001", "draft": NOT, "check": NOT, "decided": None, "reason": ""}]


def test_merge_keeps_agreed_labels_and_takes_the_third_pass():
    merged, _, _, decided, _ = blind_labels.merge(items(), rows())
    assert [i.label_status for i in merged] == ["checked", "checked"]
    assert merged[0].labels.severity == 2 and "third pass decided: Rule 5" in merged[0].notes
    assert merged[0].notes.startswith("search only") and merged[1].notes == ""
    assert list(decided) == ["D6-001"]


def test_merge_twice_gives_the_same_items():
    once, *_ = blind_labels.merge(items(), rows())
    twice, *_ = blind_labels.merge(once, rows())
    assert twice == once and twice[0].notes.count("Check pass") == 1


def test_merge_refuses_missing_extra_or_undecided_items():
    with pytest.raises(ValueError, match="no third pass"):
        blind_labels.merge(items(), rows(decided=False))
    with pytest.raises(ValueError, match="No second-pass"):
        blind_labels.merge(items(), rows()[:1])
    with pytest.raises(ValueError, match="not in the blind file"):
        blind_labels.merge(items()[:1], rows())


def test_section_has_the_agreement_table_and_replaces_itself(tmp_path):
    merged, *rest = blind_labels.merge(items(), rows())
    lines = blind_labels.section(merged, *rest)
    text = "\n".join(lines)
    assert "| severity | 50% | 0% | 100% |" in text and "| all fields equal | 50% | 0% | 100% |" in text
    assert "Third pass: 1 items; it kept the draft on 1 and changed it on 0. Fields that differed: severity 1." in text
    path = tmp_path / "agreement.md"
    path.write_text("# Label check\n\nOld text.\n")
    blind_labels.write_section(lines, path)
    blind_labels.write_section(lines, path)
    out = path.read_text()
    assert out.count(blind_labels.SECTION) == 1 and out.startswith("# Label check\n\nOld text.\n\n## Blind window")
