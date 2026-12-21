"""Tests for the retrieval evaluation helpers."""
from datetime import date

from eval.run_retrieval_eval import choose_threshold, recall_at, reciprocal_rank
from sdm.retrieval import Chunk, Hit


def hit(cid: str, rank: int) -> Hit:
    chunk = Chunk(chunk_id=cid, clause_id=cid, doc_id="D", doc_type="policy", supplier_id=None, part_family=None,
                  effective_date=date(2020, 1, 1), superseded=False, title="T", heading="", text="x", source_file="f")
    return Hit(chunk=chunk, rank=rank, vector_score=0, bm25_score=0)


HITS = [hit("C-A-X-1", 1), hit("C-A-X-2", 2), hit("C-A-X-3", 3)]


def test_recall_and_rr():
    assert recall_at(HITS, ["C-A-X-2"]) == 1.0
    assert recall_at(HITS, ["C-A-X-2", "C-A-X-9"]) == 0.5
    assert recall_at(HITS, ["C-A-X-3"], k=2) == 0.0
    assert reciprocal_rank(HITS, ["C-A-X-3", "C-A-X-2"]) == 0.5
    assert reciprocal_rank(HITS, ["C-A-X-9"]) == 0.0


def test_choose_threshold():
    sweep = [{"min_cosine": None, "recall_at_5": 0.80}, {"min_cosine": 0.1, "recall_at_5": 0.80},
             {"min_cosine": 0.3, "recall_at_5": 0.79}, {"min_cosine": 0.5, "recall_at_5": 0.60}]
    assert choose_threshold(sweep)["min_cosine"] == 0.3
    assert choose_threshold([{"min_cosine": None, "recall_at_5": 0.8}, {"min_cosine": 0.1, "recall_at_5": 0.1}])["min_cosine"] is None
