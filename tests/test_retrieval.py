"""Tests for retrieval with the HashEmbedder only: no network, no model download."""
import math
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from sdm.retrieval import (
    BM25, Chunk, Document, HashEmbedder, Hit, Index, chunk_document, chunk_documents, cited_ids,
    format_sources, load_documents, parse_document, rrf, tokenize,
)

FIXTURES = Path(__file__).parent / "fixtures" / "docs"

HEAD = "---\ndoc_id: D-1\ntype: playbook\neffective_date: 2024-01-01\ntitle: T\n---\n"


@pytest.fixture(scope="module")
def docs() -> list[Document]:
    return load_documents(FIXTURES)


@pytest.fixture(scope="module")
def index(docs) -> Index:
    return Index.build(chunk_documents(docs), HashEmbedder())


def by_id(docs, doc_id):
    return next(d for d in docs if d.doc_id == doc_id)


# Frontmatter and loading

def test_load_fixtures(docs):
    assert [d.doc_id for d in docs] == ["CT-S01-2023", "CT-S01", "CT-S03", "PB-LOG", "PB-SI", "PF-MAG-DUAL"]
    ct = by_id(docs, "CT-S01")
    assert ct.doc_type == "contract" and ct.supplier_id == "S01" and ct.part_family == "mcu"
    assert ct.effective_date == date(2025, 1, 1) and ct.supersedes == "CT-S01-2023"
    assert ct.title == "Supply agreement, Renesas Electronics"


def test_quoted_values(docs):
    pb = by_id(docs, "PB-SI")
    assert pb.doc_id == "PB-SI" and pb.doc_type == "playbook" and pb.title == "Playbook: site incident at a supplier"
    assert pb.effective_date == date(2024, 7, 1) and pb.supplier_id is None


def test_superseded_flag(docs):
    assert by_id(docs, "CT-S01-2023").superseded is True
    assert by_id(docs, "CT-S01").superseded is False


def test_missing_or_empty_directory(tmp_path):
    assert load_documents(tmp_path / "nope") == []
    assert load_documents(tmp_path) == []
    (tmp_path / "README.md").write_text("# not a document")
    assert load_documents(tmp_path) == []


@pytest.mark.parametrize("text, message", [
    ("no frontmatter\n", "no frontmatter"),
    ("---\ndoc_id: X\n", "not closed"),
    ("---\ndoc_id X\n---\n", "without 'key: value'"),
    ("---\ndoc_id: X\ntype: playbook\ntitle: T\n---\n", "missing frontmatter keys: effective_date"),
    ("---\ndoc_id: X\ntype: memo\neffective_date: 2024-01-01\ntitle: T\n---\n", "type must be"),
    ("---\ndoc_id: X\ntype: policy\neffective_date: 1 Jan 2024\ntitle: T\n---\n", "not an ISO date"),
    (HEAD + "## C-PB-SI-1 A\nx\n## C-PB-SI-1 B\ny\n", "duplicate clause IDs: C-PB-SI-1"),
])
def test_bad_files_raise_naming_the_file(text, message):
    with pytest.raises(ValueError, match=message) as err:
        parse_document(text, "bad.md")
    assert "bad.md" in str(err.value)


def test_bad_file_in_directory_names_it(tmp_path):
    (tmp_path / "good.md").write_text(HEAD + "## C-PB-X-1 A\ntext\n")
    (tmp_path / "broken.md").write_text("oops\n")
    with pytest.raises(ValueError, match="broken.md"):
        load_documents(tmp_path)


def test_duplicate_doc_id_in_directory(tmp_path):
    (tmp_path / "a.md").write_text(HEAD)
    (tmp_path / "b.md").write_text(HEAD)
    with pytest.raises(ValueError, match="duplicate doc_id: D-1"):
        load_documents(tmp_path)


# Clause markup

@pytest.mark.parametrize("line, heading, first_text", [
    ("## C-PB-X-1 Title here", "Title here", ""),
    ("# C-PB-X-1 Level one", "Level one", ""),
    ("#### C-PB-X-1", "Section", ""),
    ("**C-PB-X-1** Bold text", "Section", "Bold text"),
    ("**C-PB-X-1.** Bold with dot", "Section", "Bold with dot"),
    ("- C-PB-X-1 List item", "Section", "List item"),
    ("* C-PB-X-1 Star item", "Section", "Star item"),
    ("3. C-PB-X-1 Numbered item", "Section", "Numbered item"),
    ("[C-PB-X-1] Bracketed", "Section", "Bracketed"),
    ("**[C-PB-X-1]** Bold bracket", "Section", "Bold bracket"),
    ("## C-PB-X-1: Colon form", "Colon form", ""),
])
def test_accepted_clause_markup(line, heading, first_text):
    doc = parse_document(HEAD + f"## Section\n{line}\nBody line.\n", "m.md")
    assert [c.clause_id for c in doc.clauses] == ["C-PB-X-1"]
    clause = doc.clauses[0]
    assert clause.heading == heading
    assert clause.text == (f"{first_text}\nBody line." if first_text else "Body line.")


@pytest.mark.parametrize("line", [
    "See C-PB-X-2 for details.",
    "C-PB-X-2 applies here as well.",    # bare ID at line start is a wrapped reference
    "The clause **C-PB-X-2** is cited.",
    "## Notes on C-PB-X-2",
    "C-PB-X-2x is not an ID",
])
def test_ids_in_body_text_do_not_start_clauses(line):
    doc = parse_document(HEAD + f"## C-PB-X-1 One\nStart.\n{line}\n", "m.md")
    assert [c.clause_id for c in doc.clauses] == ["C-PB-X-1"]
    if not line.startswith("##"):
        assert line in doc.clauses[0].text


def test_reference_on_wrapped_line_stays_in_clause(docs):
    fm3 = next(c for c in by_id(docs, "CT-S01").clauses if c.clause_id == "C-S01-FM-3")
    assert "C-S01-FM-2 still applies" in fm3.text


def test_section_headings_are_not_clause_text(docs):
    pb = by_id(docs, "PB-SI")
    assert [c.clause_id for c in pb.clauses] == ["C-PB-SI-1", "C-PB-SI-2", "C-PB-SI-3", "C-PB-SI-4"]
    assert pb.clauses[1].heading == "1. Confirm the event"
    assert pb.clauses[2].heading == "2. Choose options"
    assert "Choose options" not in pb.clauses[1].text
    assert pb.preamble == "Applies when triage reports a fire, explosion or accident at a supplier site."


def test_crlf_file(docs):
    pf = by_id(docs, "PF-MAG-DUAL")
    assert (FIXTURES / "pf-mag-dual.md").read_bytes().count(b"\r\n") > 5
    assert [c.clause_id for c in pf.clauses] == ["C-PF-MAG-1", "C-PF-MAG-2", "C-PF-MAG-3", "C-PF-MAG-4"]
    assert all("\r" not in c.text for c in pf.clauses)
    assert pf.part_family == "magnets"


def test_crlf_string_parses_like_lf():
    lf = HEAD + "## C-PB-X-1 A\nline one\nline two\n"
    assert parse_document(lf.replace("\n", "\r\n"), "a.md") == parse_document(lf, "a.md")


def test_bom_is_ignored():
    assert parse_document("﻿" + HEAD, "a.md").doc_id == "D-1"


# Chunks

def test_one_chunk_per_clause_and_preamble(docs):
    chunks = chunk_document(by_id(docs, "CT-S01"))
    assert [c.chunk_id for c in chunks] == ["CT-S01-preamble", "C-S01-FM-1", "C-S01-FM-2", "C-S01-FM-3",
                                            "C-S01-AL-1", "C-S01-AL-2"]
    pre = chunks[0]
    assert pre.clause_id is None and pre.citation_id == "CT-S01-preamble"
    fm2 = chunks[2]
    assert fm2.clause_id == "C-S01-FM-2" and fm2.doc_type == "contract" and fm2.supplier_id == "S01"
    assert fm2.heading == "Force majeure: notice" and fm2.source_file == "ct-s01.md"
    assert "Force majeure: notice" in fm2.search_text and "Renesas" in fm2.search_text


def test_no_preamble_chunk_when_empty(docs):
    assert all(not c.chunk_id.endswith("preamble") for c in chunk_document(by_id(docs, "CT-S03")))


def test_long_clause_becomes_overlapping_windows():
    words = [f"w{i}" for i in range(100)]
    doc = parse_document(HEAD + "## C-PB-X-1 Long\n" + " ".join(words) + "\n", "a.md")
    chunks = chunk_document(doc, max_words=40, overlap=10)
    assert [c.chunk_id for c in chunks] == ["C-PB-X-1#1", "C-PB-X-1#2", "C-PB-X-1#3"]
    texts = [c.text.split() for c in chunks]
    assert texts[0] == words[0:40] and texts[1] == words[30:70] and texts[2] == words[60:100]
    assert all(c.clause_id == "C-PB-X-1" for c in chunks)


def test_short_clause_has_no_overlap_or_windows(docs):
    chunks = chunk_document(by_id(docs, "CT-S01"), max_words=220, overlap=40)
    assert not any("#" in c.chunk_id for c in chunks)


def test_bad_window_settings():
    doc = parse_document(HEAD, "a.md")
    with pytest.raises(ValueError, match="overlap"):
        chunk_document(doc, max_words=10, overlap=10)


def test_superseded_chunk_ids(docs):
    old = chunk_document(by_id(docs, "CT-S01-2023"))
    assert [c.chunk_id for c in old] == ["CT-S01-2023:C-S01-FM-1", "CT-S01-2023:C-S01-FM-2"]
    assert all(c.superseded for c in old)
    assert old[1].citation_id == "CT-S01-2023:C-S01-FM-2" and old[1].clause_id == "C-S01-FM-2"


def test_clause_id_reused_by_two_current_documents():
    a = parse_document(HEAD.replace("D-1", "A") + "## C-PB-X-1 A\nx\n", "a.md")
    b = parse_document(HEAD.replace("D-1", "B") + "## C-PB-X-1 B\ny\n", "b.md")
    with pytest.raises(ValueError, match="more than one current document: C-PB-X-1"):
        chunk_documents([a, b])


# Embedders, BM25 and RRF

def test_hash_embedder_is_deterministic_and_normalised():
    e = HashEmbedder()
    a, b = e.embed(["force majeure notice", "force majeure notice"])
    assert a == b and len(a) == 256 and e.name == "hash-256"
    assert math.isclose(sum(x * x for x in a), 1.0)
    assert e.embed([""])[0] == [0.0] * 256


def test_hash_embedder_similarity_follows_word_overlap():
    e = HashEmbedder()
    q, near, far = e.embed(["supplier fire notice", "fire at supplier notice period", "magnet licence China"])
    dot = lambda u, v: sum(x * y for x, y in zip(u, v))  # noqa: E731
    assert dot(q, near) > dot(q, far)


def test_tokenize():
    assert tokenize("The Force-Majeure notice, in 3 days!") == ["force", "majeure", "notice", "3", "days"]
    assert tokenize("The cat", drop_stopwords=False) == ["the", "cat"]


def test_bm25_order_on_toy_case():
    docs = [["fire", "plant", "fire"], ["fire", "magnet", "licence", "china", "export"], ["magnet", "licence"]]
    bm = BM25(docs)
    s = bm.scores(["fire"])
    assert s[0] > s[1] > 0 and s[2] == 0
    s = bm.scores(["licence", "china"])
    assert s[1] > s[2] > 0 and s[0] == 0
    assert all(v >= 0 for v in bm.idf.values())


def test_bm25_idf_never_negative_for_common_terms():
    bm = BM25([["a", "b"], ["a"], ["a", "c"]])
    assert bm.idf["a"] > 0 and bm.idf["c"] > bm.idf["a"]


def test_bm25_formula():
    bm = BM25([["x", "y"], ["y", "z", "z"]])
    idf_x = math.log(1 + (2 - 1 + 0.5) / (1 + 0.5))
    expected = idf_x * 1 * 2.5 / (1 + 1.5 * (1 - 0.75 + 0.75 * 2 / 2.5))
    assert math.isclose(bm.scores(["x"])[0], expected)


def test_rrf_arithmetic():
    scores = rrf([["a", "b", "c"], ["b", "a"]], k=60)
    assert math.isclose(scores["a"], 1 / 61 + 1 / 62)
    assert math.isclose(scores["b"], 1 / 62 + 1 / 61)
    assert math.isclose(scores["c"], 1 / 63)
    assert rrf([]) == {}
    assert math.isclose(rrf([["x"]], k=0)["x"], 1.0)


# Search

def test_each_mode_finds_the_notice_clause(index):
    for mode in ("hybrid", "vector", "bm25"):
        hits = index.search("force majeure notice working days", k=3, mode=mode)
        assert hits[0].chunk.clause_id in {"C-S01-FM-2", "C-S03-FM-1"}, mode
        assert [h.rank for h in hits] == list(range(1, len(hits) + 1))


def test_hit_scores(index):
    hit = index.search("allocation firm orders", k=1)[0]
    assert hit.rrf_score is not None and hit.bm25_score > 0
    assert index.search("allocation firm orders", k=1, mode="bm25")[0].rrf_score is None
    vec = index.search("allocation firm orders", k=1, mode="vector")[0]
    assert -1.0 <= vec.vector_score <= 1.0 and vec.rrf_score is None


def test_hybrid_rrf_scores_match_formula(index):
    hits = index.search("allocation firm orders", k=50, mode="hybrid", candidates=50)
    vector = [h.chunk.chunk_id for h in index.search("allocation firm orders", k=50, mode="vector")]
    bm25 = [h.chunk.chunk_id for h in index.search("allocation firm orders", k=50, mode="bm25")]
    top = hits[0]
    expected = 0.0
    for ranking in (vector, bm25):
        if top.chunk.chunk_id in ranking:
            expected += 1 / (60 + ranking.index(top.chunk.chunk_id) + 1)
    assert math.isclose(top.rrf_score, expected)


def test_bm25_mode_returns_only_word_matches(index):
    hits = index.search("licence", k=10, mode="bm25")
    assert hits and all(h.bm25_score > 0 for h in hits)
    assert index.search("zzzz", mode="bm25") == []


def test_supplier_filter_keeps_general_chunks(index):
    hits = index.search("force majeure notice", k=20, supplier_ids=["S03"])
    suppliers = {h.chunk.supplier_id for h in hits}
    assert "S01" not in suppliers and "S03" in suppliers and None in suppliers


def test_doc_type_filter(index):
    hits = index.search("supplier", k=20, doc_types=["playbook"])
    assert hits and {h.chunk.doc_type for h in hits} == {"playbook"}
    assert index.search("supplier", doc_types=["memo"]) == []


def test_min_cosine_vector_mode(index):
    all_hits = index.search("air freight cost", k=50, mode="vector")
    kept = index.search("air freight cost", k=50, mode="vector", min_cosine=0.2)
    assert len(kept) < len(all_hits)
    assert all(h.vector_score >= 0.2 for h in kept)


def test_min_cosine_hybrid_keeps_bm25_matches(index):
    hits = index.search("air freight cost", k=50, mode="hybrid", min_cosine=0.99)
    assert hits and all(h.vector_score >= 0.99 or h.bm25_score > 0 for h in hits)
    assert any(h.vector_score < 0.99 for h in hits), "a BM25 match below the threshold stays"
    assert index.search("zzzz qqqq", mode="hybrid", min_cosine=0.99) == []


def test_min_cosine_hybrid_drops_vector_only_noise(index):
    # Without a threshold the vector ranker adds chunks that share no query word; with one, a
    # hybrid hit must either reach the threshold or hold a query word.
    loose = index.search("air freight cost", k=50, mode="hybrid")
    assert any(h.bm25_score == 0 for h in loose)
    strict = index.search("air freight cost", k=50, mode="hybrid", min_cosine=0.3)
    assert strict and all(h.vector_score >= 0.3 or h.bm25_score > 0 for h in strict)
    assert len(strict) < len(loose)


def test_superseded_ranks_after_current(index):
    hits = index.search("force majeure notice seven working days fire flood earthquake", k=20)
    flags = [h.chunk.superseded for h in hits]
    assert True in flags
    assert flags == sorted(flags), "every current chunk comes before any superseded one"
    bm = index.search("seven working days", k=20, mode="bm25")
    assert bm[-1].chunk.superseded


def test_windows_of_one_clause_are_deduplicated():
    text = " ".join(["licence delay magnet"] * 60)
    doc = parse_document(HEAD + "## C-PB-X-1 Long\n" + text + "\n## C-PB-X-2 Short\nlicence\n", "a.md")
    index = Index.build(chunk_document(doc, max_words=40, overlap=10), HashEmbedder())
    assert len(index.chunks) > 3
    for mode in ("hybrid", "vector", "bm25"):
        ids = [h.chunk.citation_id for h in index.search("licence delay magnet", k=10, mode=mode)]
        assert ids.count("C-PB-X-1") == 1, mode


def test_empty_query_and_empty_index(index):
    assert index.search("") == [] and index.search("   ") == []
    empty = Index.build([], HashEmbedder())
    assert empty.search("anything") == []


def test_unknown_mode(index):
    with pytest.raises(ValueError, match="Valid: hybrid, vector, bm25"):
        index.search("x", mode="dense")


def test_save_and_load(tmp_path, index):
    path = tmp_path / "idx.json"
    index.save(path)
    loaded = Index.load(path, HashEmbedder())
    assert [c.chunk_id for c in loaded.chunks] == [c.chunk_id for c in index.chunks]
    q = "allocation firm orders"
    assert [h.chunk.chunk_id for h in loaded.search(q)] == [h.chunk.chunk_id for h in index.search(q)]


def test_load_refuses_another_embedder(tmp_path, index):
    path = tmp_path / "idx.json"
    index.save(path)
    with pytest.raises(ValueError, match="hash-256"):
        Index.load(path, HashEmbedder(dim=128))


# Sources and citations

def test_format_sources(index):
    hits = index.search("notifies in writing within three working days", k=2, supplier_ids=["S01"],
                        doc_types=["contract"])
    text = format_sources(hits)
    assert text.startswith("[1] (C-S01-FM-2 | contract CT-S01 | S01 | effective 2025-01-01)\nForce majeure: notice\n")
    assert "\n\n[2] (" in text


def test_format_sources_part_family_and_superseded():
    def chunk(**kw):
        base = dict(chunk_id="C-PF-MAG-1", clause_id="C-PF-MAG-1", doc_id="PF-MAG", doc_type="policy",
                    supplier_id=None, part_family="magnets", effective_date=date(2024, 1, 1), superseded=False,
                    title="T", heading="", text="Clause text.", source_file="x.md")
        return Chunk(**(base | kw))
    hits = [Hit(chunk=chunk(), rank=1, vector_score=0, bm25_score=0),
            Hit(chunk=chunk(doc_id="CT-OLD", superseded=True, part_family=None, chunk_id="CT-OLD:C-PF-MAG-1"),
                rank=2, vector_score=0, bm25_score=0)]
    text = format_sources(hits)
    assert "[1] (C-PF-MAG-1 | policy PF-MAG | magnets | effective 2024-01-01)\nClause text." in text
    assert "[2] (CT-OLD:C-PF-MAG-1 | policy CT-OLD | general | effective 2024-01-01 | superseded)" in text
    assert format_sources([]) == ""


def test_cited_ids(index):
    hits = index.search("force majeure", k=3)
    ids = [h.chunk.citation_id for h in hits]
    answer = "Notify within three days [2]. See also [1, 3] and [1][2]. Ignore [0], [9] and [x]."
    assert cited_ids(answer, hits) == [ids[1], ids[0], ids[2]]
    assert cited_ids("no citations", hits) == []
    assert cited_ids("[1]", []) == []


# Offline guarantee

def test_import_does_not_load_fastembed():
    code = "import sys, sdm.retrieval; print('fastembed' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                         env={"PYTHONPATH": str(Path(__file__).parents[1] / "src"), "PATH": ""})
    assert out.stdout.strip() == "False"


def test_build_index_script_handles_missing_docs(tmp_path, monkeypatch, capsys):
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_index", Path(__file__).parents[1] / "scripts" / "build_index.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "DOCS_DIR", tmp_path / "missing")
    assert module.main() == 0
    assert "nothing to index" in capsys.readouterr().out


# Review fixes (one test per real bug)

def test_k_zero_or_negative_returns_nothing(index):
    assert index.search("force majeure", k=0) == []
    assert index.search("force majeure", k=-1, mode="vector") == []


def test_candidates_must_be_positive(index):
    with pytest.raises(ValueError, match="candidates"):
        index.search("force majeure", candidates=0)


def test_section_heading_closes_the_open_clause():
    doc = parse_document(HEAD + "## C-PB-X-1 Notice\nNotify within three days.\n\n## 4. Termination\n"
                         "This section covers termination.\n\n## C-PB-X-2 End\nSix months.\n", "a.md")
    assert doc.clauses[0].text == "Notify within three days."
    assert "termination" not in doc.clauses[0].text.lower()
    assert doc.preamble == "This section covers termination."
    assert doc.clauses[1].heading == "End"


def test_non_utf8_file_names_the_file(tmp_path):
    (tmp_path / "latin.md").write_bytes(HEAD.encode() + "Z\xfcrich".encode("latin-1"))
    with pytest.raises(ValueError, match="latin.md: not UTF-8"):
        load_documents(tmp_path)


@pytest.mark.parametrize("line", ["**C-PB-X-1:** Notify within three days.", "**C-PB-X-1**: Notify within three days.",
                                  "[C-PB-X-1]: Notify within three days."])
def test_colon_forms_leave_no_markup(line):
    doc = parse_document(HEAD + line + "\n", "a.md")
    assert doc.clauses[0].text == "Notify within three days."


def test_closing_hashes_are_stripped_from_clause_heading():
    doc = parse_document(HEAD + "## C-PB-X-1 Notice ##\ntext\n", "a.md")
    assert doc.clauses[0].heading == "Notice"


def test_tokenize_keeps_accented_letters():
    assert tokenize("Zürich Größe Müller") == ["zürich", "größe", "müller"]
    bm = BM25([tokenize("Möller ledger"), tokenize("Müller contract")])
    assert bm.scores(tokenize("Müller")) [0] == 0 and bm.scores(tokenize("Müller"))[1] > 0


def test_long_clause_cannot_crowd_out_other_clauses():
    long_text = " ".join(["force majeure notice"] * 200)
    doc = parse_document(HEAD + "## C-PB-X-1 Long\n" + long_text + "\n## C-PB-X-2 Notice\nforce majeure notice "
                         "in writing\n## C-PB-X-3 Allocation\nforce majeure allocation\n", "a.md")
    index = Index.build(chunk_document(doc, max_words=20, overlap=5), HashEmbedder())
    assert len(index.chunks) > 20
    for mode in ("hybrid", "vector", "bm25"):
        ids = [h.chunk.citation_id for h in index.search("force majeure notice", k=3, mode=mode, candidates=5)]
        assert sorted(ids) == ["C-PB-X-1", "C-PB-X-2", "C-PB-X-3"], mode


def test_query_without_tokens_returns_nothing(index):
    assert index.search("???") == [] and index.search("!!", mode="vector") == []
    assert index.search("the", mode="bm25") == []
