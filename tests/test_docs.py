"""Checks on the documents in data/docs/ (format: docs/documents.md)."""
import re

import pytest

from sdm.retrieval import DOCS_DIR, chunk_documents, load_documents

DOCS = load_documents(DOCS_DIR)
BY_ID = {d.doc_id: d for d in DOCS}
EVENT_PLAYBOOKS = {"PB-SI", "PB-NH", "PB-LS", "PB-LA", "PB-TP", "PB-LB", "PB-FN", "PB-CY", "PB-OT"}


def words(doc) -> int:
    return len(" ".join([doc.preamble, *(c.heading + " " + c.text for c in doc.clauses)]).split())


def test_documents_load_and_chunk():
    assert len(DOCS) >= 25
    chunks = chunk_documents(DOCS)
    assert len(chunks) > 300


def test_one_contract_per_supplier_with_a_part(company):
    with_parts = {sid for p in company.parts.values() for sid in (p.primary_supplier_id, p.alt_supplier_id) if sid}
    contracts = {d.supplier_id for d in DOCS if d.doc_type == "contract" and not d.superseded}
    assert contracts == with_parts


def test_one_playbook_per_event_type():
    assert EVENT_PLAYBOOKS <= {d.doc_id for d in DOCS if d.doc_type == "playbook"}


def test_policies_for_stock_allocation_and_dual_sourcing():
    assert {"PF-SS", "PF-AL", "PF-DS"} <= {d.doc_id for d in DOCS if d.doc_type == "policy"}


def test_two_superseded_contracts():
    old = [d for d in DOCS if d.superseded]
    assert {d.doc_id for d in old} == {"CT-S01-2018", "CT-S12-2018"}
    for d in old:
        current = next(c for c in DOCS if c.supersedes == d.doc_id)
        assert d.effective_date < current.effective_date
        shared = {c.clause_id for c in d.clauses} & {c.clause_id for c in current.clauses}
        changed = [cid for cid in shared
                   if next(c.text for c in d.clauses if c.clause_id == cid)
                   != next(c.text for c in current.clauses if c.clause_id == cid)]
        assert changed, f"{d.doc_id} should hold outdated versions of some clauses"


@pytest.mark.parametrize("doc", DOCS, ids=lambda d: d.doc_id)
def test_document_rules(doc, company):
    assert doc.clauses, f"{doc.source_file}: no clauses parsed"
    scope = doc.supplier_id if doc.doc_type == "contract" else {"playbook": "PB", "policy": "PF"}[doc.doc_type]
    for clause in doc.clauses:
        assert clause.clause_id.startswith(f"C-{scope}-"), clause.clause_id
        assert clause.text, f"{clause.clause_id} has no text"
    if doc.doc_type == "contract":
        assert doc.supplier_id in company.suppliers and doc.doc_id.startswith(f"CT-{doc.supplier_id}")
    assert 200 <= words(doc) <= 650, f"{doc.source_file}: {words(doc)} words"
    text = (DOCS_DIR / doc.source_file).read_text(encoding="utf-8")
    assert "—" not in text and "–" not in text, "no long dashes"
    known = {*company.suppliers, *company.sites, *company.parts, *company.products, *company.lanes}
    for ref in set(re.findall(r"\b(SS\d{2}|S\d{2}|PT\d{2}|P\d|L\d)\b", text)):
        assert ref in known, f"{doc.source_file}: unknown ID {ref}"
