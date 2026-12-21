"""Hybrid retrieval over playbooks, contracts and policies (course L3).

Documents (format in docs/documents.md) are cut into one chunk per clause. Each chunk is
ranked by cosine similarity of embeddings and by BM25; hybrid search merges the two rankings
with Reciprocal Rank Fusion. Results come back as numbered, citable sources.

Run: uv run python -m sdm.retrieval "force majeure notice period Renesas"
"""
import hashlib
import json
import math
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel

from sdm.paths import DATA_DIR, ROOT

DOCS_DIR = DATA_DIR / "docs"
INDEX_PATH = DATA_DIR / "index" / "docs_index.json"
FASTEMBED_CACHE = ROOT / ".cache" / "fastembed"
FASTEMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

DocType = Literal["playbook", "contract", "policy"]
Mode = Literal["hybrid", "vector", "bm25"]
REQUIRED_KEYS = ("doc_id", "type", "effective_date", "title")
CLAUSE_ID = r"C-[A-Z0-9]+-[A-Z0-9]+-\d+"


# Documents

class Clause(BaseModel):
    clause_id: str
    heading: str
    text: str


class Document(BaseModel):
    doc_id: str
    doc_type: DocType
    supplier_id: str | None = None
    part_family: str | None = None
    effective_date: date
    title: str
    supersedes: str | None = None
    superseded: bool = False
    preamble: str = ""
    clauses: list[Clause]
    source_file: str


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def parse_frontmatter(text: str, name: str) -> tuple[dict[str, str], str]:
    """Split '---' frontmatter from the body. Keys and values are plain strings."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{name}: no frontmatter (the file must start with a '---' line)")
    try:
        end = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "---")
    except StopIteration:
        raise ValueError(f"{name}: frontmatter is not closed with a '---' line") from None
    meta = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"{name}: frontmatter line without 'key: value': {line.strip()!r}")
        meta[key.strip()] = _unquote(value)
    return meta, "\n".join(lines[end + 1:])


# A clause starts at line start: heading marks, list marker, bold or brackets, then the ID.
# At least one of these marks is needed, so a wrapped line that starts with a reference
# ("C-S01-FM-2 applies ...") stays clause text.
CLAUSE_START = re.compile(
    r"^\s{0,3}(?P<hashes>#{1,6}\s+)?(?P<item>[-*+]\s+|\d+[.)]\s+)?(?P<bold>\*\*|__)?(?P<bracket>\[)?"
    rf"(?P<id>{CLAUSE_ID})\]?[.:]?(?:\*\*|__)?[.:]?(?=\s|$)(?P<rest>.*)$")


def _clause_start(line: str) -> re.Match | None:
    match = CLAUSE_START.match(line)
    if match and any(match.group(g) for g in ("hashes", "item", "bold", "bracket")):
        return match
    return None
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(?P<title>.*?)\s*#*\s*$")


def parse_clauses(body: str, name: str) -> tuple[str, list[Clause]]:
    """Return (preamble, clauses).

    Non-clause headings are section titles: they end the open clause and become the heading
    of later clauses that have none of their own. Text outside every clause (before the first
    clause, or between a section title and the next clause) goes to the preamble.
    """
    preamble: list[str] = []
    clauses: list[Clause] = []
    section = ""
    current: dict | None = None
    for line in body.split("\n"):
        start = _clause_start(line)
        if start:
            if current:
                clauses.append(_finish(current))
            rest = start.group("rest").strip()
            if start.group("hashes"):
                rest = re.sub(r"\s+#+$", "", rest)
                current = {"id": start.group("id"), "heading": rest or section, "lines": []}
            else:
                current = {"id": start.group("id"), "heading": section, "lines": [rest] if rest else []}
            continue
        heading = HEADING.match(line)
        if heading:
            section = heading.group("title")
            if current:
                clauses.append(_finish(current))
                current = None
            continue
        (current["lines"] if current else preamble).append(line)
    if current:
        clauses.append(_finish(current))
    seen = Counter(c.clause_id for c in clauses)
    if dupes := [cid for cid, n in seen.items() if n > 1]:
        raise ValueError(f"{name}: duplicate clause IDs: {', '.join(dupes)}")
    return _tidy(preamble), clauses


def _tidy(lines: list[str]) -> str:
    return re.sub(r"\n{3,}", "\n\n", "\n".join(line.rstrip() for line in lines)).strip()


def _finish(current: dict) -> Clause:
    return Clause(clause_id=current["id"], heading=current["heading"], text=_tidy(current["lines"]))


def parse_document(text: str, name: str) -> Document:
    """Parse one document. Raises ValueError naming the file on any problem."""
    text = text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")
    meta, body = parse_frontmatter(text, name)
    missing = [k for k in REQUIRED_KEYS if not meta.get(k)]
    if missing:
        raise ValueError(f"{name}: missing frontmatter keys: {', '.join(missing)}")
    if meta["type"] not in ("playbook", "contract", "policy"):
        raise ValueError(f"{name}: type must be playbook, contract or policy, got {meta['type']!r}")
    try:
        effective = date.fromisoformat(meta["effective_date"])
    except ValueError:
        raise ValueError(f"{name}: effective_date is not an ISO date: {meta['effective_date']!r}") from None
    preamble, clauses = parse_clauses(body, name)
    return Document(
        doc_id=meta["doc_id"], doc_type=meta["type"], supplier_id=meta.get("supplier_id") or None,
        part_family=meta.get("part_family") or None, effective_date=effective, title=meta["title"],
        supersedes=meta.get("supersedes") or None, preamble=preamble, clauses=clauses, source_file=name)


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise ValueError(f"{path.name}: not UTF-8 text") from None


def load_documents(directory: Path = DOCS_DIR) -> list[Document]:
    """Read every *.md except README.md. A missing or empty directory gives []."""
    if not directory.is_dir():
        return []
    docs = [parse_document(_read(p), p.name)
            for p in sorted(directory.glob("*.md")) if p.name.lower() != "readme.md"]
    counts = Counter(d.doc_id for d in docs)
    if dupes := [d for d, n in counts.items() if n > 1]:
        raise ValueError(f"{directory}: duplicate doc_id: {', '.join(dupes)}")
    replaced = {d.supersedes for d in docs if d.supersedes}
    return [d.model_copy(update={"superseded": d.doc_id in replaced}) for d in docs]


# Chunks

class Chunk(BaseModel):
    chunk_id: str
    clause_id: str | None
    doc_id: str
    doc_type: DocType
    supplier_id: str | None
    part_family: str | None
    effective_date: date
    superseded: bool
    title: str
    heading: str
    text: str
    source_file: str

    @property
    def search_text(self) -> str:
        """What the rankers see: document title, clause heading and clause text."""
        return f"{self.title}. {self.heading}. {self.text}"

    @property
    def citation_id(self) -> str:
        """The ID a note cites: the clause ID, prefixed with the doc_id for a superseded
        version, or the chunk ID for a preamble. Windows of one clause share it."""
        if self.clause_id is None:
            return self.chunk_id
        return f"{self.doc_id}:{self.clause_id}" if self.superseded else self.clause_id


def _windows(words: list[str], max_words: int, overlap: int) -> list[str]:
    step = max(1, max_words - overlap)
    out = []
    for start in range(0, len(words), step):
        out.append(" ".join(words[start:start + max_words]))
        if start + max_words >= len(words):
            break
    return out


def chunk_document(doc: Document, max_words: int = 220, overlap: int = 40) -> list[Chunk]:
    """One chunk per clause; a clause longer than max_words becomes overlapping windows
    (<clause_id>#1, #2, ...). A non-empty preamble is its own chunk (<doc_id>-preamble)."""
    if not 0 <= overlap < max_words:
        raise ValueError("overlap must be at least 0 and less than max_words")
    base = dict(doc_id=doc.doc_id, doc_type=doc.doc_type, supplier_id=doc.supplier_id,
                part_family=doc.part_family, effective_date=doc.effective_date,
                superseded=doc.superseded, title=doc.title, source_file=doc.source_file)
    prefix = f"{doc.doc_id}:" if doc.superseded else ""
    chunks = []
    if doc.preamble:
        chunks.append(Chunk(chunk_id=f"{doc.doc_id}-preamble", clause_id=None, heading="",
                            text=doc.preamble, **base))
    for clause in doc.clauses:
        words = clause.text.split()
        cid = f"{prefix}{clause.clause_id}"
        if len(words) <= max_words:
            chunks.append(Chunk(chunk_id=cid, clause_id=clause.clause_id, heading=clause.heading,
                                text=clause.text, **base))
            continue
        for n, window in enumerate(_windows(words, max_words, overlap), 1):
            chunks.append(Chunk(chunk_id=f"{cid}#{n}", clause_id=clause.clause_id,
                                heading=clause.heading, text=window, **base))
    return chunks


def chunk_documents(docs: list[Document], **kwargs) -> list[Chunk]:
    """Chunk every document. Raises ValueError if two current documents share a clause ID."""
    chunks = [c for d in docs for c in chunk_document(d, **kwargs)]
    counts = Counter(c.chunk_id for c in chunks)
    if dupes := [cid for cid, n in counts.items() if n > 1]:
        raise ValueError(f"clause IDs used in more than one current document: {', '.join(sorted(dupes))}")
    return chunks


# Embeddings

class Embedder(Protocol):
    name: str
    dim: int

    def embed(self, texts: list[str]) -> list[list[float]]:
        """One L2-normalised vector per text."""
        ...


def _normalise(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    return [x / norm for x in vec] if norm else vec


class HashEmbedder:
    """Deterministic stand-in for tests: hashed unigrams and bigrams, no network, no model."""

    def __init__(self, dim: int = 256):
        self.dim = dim
        self.name = f"hash-{dim}"

    def _vector(self, text: str) -> list[float]:
        words = tokenize(text, drop_stopwords=False)
        vec = [0.0] * self.dim
        for feature in words + [f"{a} {b}" for a, b in zip(words, words[1:])]:
            digest = hashlib.md5(feature.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "little") % self.dim
            vec[index] += 1.0 if digest[4] % 2 == 0 else -1.0
        return _normalise(vec)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]


class FastEmbedder:
    """all-MiniLM-L6-v2 on CPU through fastembed. fastembed is imported here, not at module
    import, so tests and keyless runs never load it. The model is cached in .cache/fastembed."""

    def __init__(self, model_name: str = FASTEMBED_MODEL, cache_dir: Path = FASTEMBED_CACHE):
        from fastembed import TextEmbedding

        dims = {m["model"]: m["dim"] for m in TextEmbedding.list_supported_models()}
        self.name = f"fastembed:{model_name}"
        self.dim = dims.get(model_name, 384)
        self._model = TextEmbedding(model_name, cache_dir=str(cache_dir))

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [_normalise([float(x) for x in vec]) for vec in self._model.embed(texts)]


# BM25

STOPWORDS = frozenset(
    "a an and are as at be by for from has have if in into is it its of on or that the this "
    "to was were will with what when which who how do does after before our we".split())


def tokenize(text: str, drop_stopwords: bool = True) -> list[str]:
    """Lowercase alphanumeric tokens (letters with accents included), optionally without stopwords."""
    words = re.findall(r"[^\W_]+", text.lower())
    return [w for w in words if w not in STOPWORDS] if drop_stopwords else words


class BM25:
    """Okapi BM25 with k1 = 1.5, b = 0.75 and the non-negative idf log(1 + (N - n + 0.5) / (n + 0.5))."""

    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.freqs = [Counter(d) for d in docs]
        self.lengths = [len(d) for d in docs]
        self.avg_len = sum(self.lengths) / len(docs) if docs else 0.0
        n_docs = len(docs)
        doc_freq = Counter(term for d in docs for term in set(d))
        self.idf = {t: math.log(1 + (n_docs - n + 0.5) / (n + 0.5)) for t, n in doc_freq.items()}

    def scores(self, query: list[str]) -> list[float]:
        out = []
        for freq, length in zip(self.freqs, self.lengths):
            score = 0.0
            for term in query:
                tf = freq.get(term, 0)
                if tf:
                    norm = self.k1 * (1 - self.b + self.b * length / self.avg_len)
                    score += self.idf[term] * tf * (self.k1 + 1) / (tf + norm)
            out.append(score)
        return out


def rrf[T](rankings: list[list[T]], k: int = 60) -> dict[T, float]:
    """Reciprocal Rank Fusion: score(id) = sum over rankings of 1 / (k + rank), rank from 1."""
    scores: dict[T, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return scores


# Index and search

class Hit(BaseModel):
    chunk: Chunk
    rank: int
    vector_score: float
    bm25_score: float
    rrf_score: float | None = None


class Index:
    """Chunks with their vectors and a BM25 model. Build once, save as JSON, load for search."""

    def __init__(self, chunks: list[Chunk], vectors: list[list[float]], embedder: Embedder):
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors differ in length")
        self.chunks = chunks
        self.vectors = vectors
        self.embedder = embedder
        self.bm25 = BM25([tokenize(c.search_text) for c in chunks])

    @classmethod
    def build(cls, chunks: list[Chunk], embedder: Embedder) -> "Index":
        vectors = embedder.embed([c.search_text for c in chunks]) if chunks else []
        return cls(chunks, vectors, embedder)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {"embedder": self.embedder.name, "dim": self.embedder.dim,
                "chunks": [c.model_dump(mode="json") for c in self.chunks],
                "vectors": [[round(x, 6) for x in v] for v in self.vectors]}
        path.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path, embedder: Embedder) -> "Index":
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["embedder"] != embedder.name or data["dim"] != embedder.dim:
            raise ValueError(f"{path.name} was built with {data['embedder']} (dim {data['dim']}), "
                             f"not {embedder.name} (dim {embedder.dim}). Rebuild the index.")
        return cls([Chunk.model_validate(c) for c in data["chunks"]], data["vectors"], embedder)

    def _allowed(self, chunk: Chunk, supplier_ids: list[str] | None, doc_types: list[str] | None) -> bool:
        if supplier_ids is not None and chunk.supplier_id is not None and chunk.supplier_id not in supplier_ids:
            return False
        return doc_types is None or chunk.doc_type in doc_types

    def search(self, query: str, k: int = 5, mode: Mode = "hybrid", min_cosine: float | None = None,
               supplier_ids: list[str] | None = None, doc_types: list[str] | None = None,
               candidates: int = 20) -> list[Hit]:
        """Top k chunks for the query, one per clause, current documents before superseded ones.

        Filters apply before ranking; a chunk without supplier_id passes a supplier filter.
        hybrid fuses the top `candidates` of each ranker with RRF. min_cosine is the relevance
        threshold of the vector ranker: a chunk below it gets no vector rank. In hybrid mode it
        can still come in through BM25, which only ranks chunks that hold a query word.
        """
        if mode not in ("hybrid", "vector", "bm25"):
            raise ValueError(f"Unknown mode {mode!r}. Valid: hybrid, vector, bm25.")
        if candidates < 1:
            raise ValueError("candidates must be at least 1")
        if k < 1 or not self.chunks or not tokenize(query, drop_stopwords=False):
            return []
        qvec = self.embedder.embed([query])[0]
        bm25 = self.bm25.scores(tokenize(query))
        pool = [i for i, c in enumerate(self.chunks) if self._allowed(c, supplier_ids, doc_types)]
        cosine = {i: sum(a * b for a, b in zip(qvec, self.vectors[i])) for i in pool}

        by_vector = self._one_per_clause(
            sorted((i for i in pool if min_cosine is None or cosine[i] >= min_cosine),
                   key=lambda i: (-cosine[i], self.chunks[i].chunk_id)))
        by_bm25 = self._one_per_clause(
            sorted((i for i in pool if bm25[i] > 0), key=lambda i: (-bm25[i], self.chunks[i].chunk_id)))
        fused: dict[int, float] = {}
        if mode == "hybrid":
            fused = rrf([by_vector[:candidates], by_bm25[:candidates]])
            order = sorted(fused, key=lambda i: (self.chunks[i].superseded, -fused[i], self.chunks[i].chunk_id))
        elif mode == "vector":
            order = sorted(by_vector, key=lambda i: (self.chunks[i].superseded, -cosine[i], self.chunks[i].chunk_id))
        else:
            order = sorted(by_bm25, key=lambda i: (self.chunks[i].superseded, -bm25[i], self.chunks[i].chunk_id))

        return [Hit(chunk=self.chunks[i], rank=rank, vector_score=cosine[i], bm25_score=bm25[i],
                    rrf_score=fused.get(i) if mode == "hybrid" else None)
                for rank, i in enumerate(self._one_per_clause(order)[:k], 1)]

    def _one_per_clause(self, ranking: list[int]) -> list[int]:
        """Keep the best-ranked window of each clause, so one long clause cannot crowd out others."""
        seen: set[str] = set()
        out = []
        for i in ranking:
            if self.chunks[i].citation_id not in seen:
                seen.add(self.chunks[i].citation_id)
                out.append(i)
        return out


# Sources and citations

def format_sources(hits: list[Hit]) -> str:
    """Numbered source blocks for a grounded prompt: [1] (C-S01-FM-2 | contract CT-S01 | S01 | effective ...)."""
    blocks = []
    for n, hit in enumerate(hits, 1):
        c = hit.chunk
        parts = [c.citation_id, f"{c.doc_type} {c.doc_id}", c.supplier_id or c.part_family or "general",
                 f"effective {c.effective_date.isoformat()}"]
        if c.superseded:
            parts.append("superseded")
        title = f"{c.heading}\n" if c.heading else ""
        blocks.append(f"[{n}] ({' | '.join(parts)})\n{title}{c.text}")
    return "\n\n".join(blocks)


def cited_ids(answer_text: str, hits: list[Hit]) -> list[str]:
    """Clause IDs cited as [n] or [n, m] in a model answer, in order of first citation.
    Numbers outside 1..len(hits) are ignored."""
    out: list[str] = []
    for group in re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", answer_text):
        for number in re.split(r"\s*,\s*", group):
            n = int(number)
            if 1 <= n <= len(hits):
                cid = hits[n - 1].chunk.citation_id
                if cid not in out:
                    out.append(cid)
    return out


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Search the document index.")
    parser.add_argument("query")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--mode", choices=["hybrid", "vector", "bm25"], default="hybrid")
    args = parser.parse_args(argv)
    if not INDEX_PATH.exists():
        print(f"No index at {INDEX_PATH}. Build it with: uv run python scripts/build_index.py")
        return 1
    index = Index.load(INDEX_PATH, FastEmbedder())
    hits = index.search(args.query, k=args.k, mode=args.mode)
    for hit in hits:
        print(f"{hit.rank}. {hit.chunk.citation_id} ({hit.chunk.doc_id}) cos {hit.vector_score:.3f} "
              f"bm25 {hit.bm25_score:.2f}" + (f" rrf {hit.rrf_score:.4f}" if hit.rrf_score else ""))
    print()
    print(format_sources(hits))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
