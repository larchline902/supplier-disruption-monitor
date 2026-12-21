"""Retrieval evaluation (plan 3b): recall@5 and MRR for vector, BM25 and hybrid (RRF) on the
query-to-clause pairs in eval/retrieval_pairs.jsonl, and a min_cosine sweep.

    uv run python eval/run_retrieval_eval.py                       # HashEmbedder, offline
    uv run python eval/run_retrieval_eval.py --embedder fastembed  # MiniLM, needs the model

Writes eval/retrieval.md (and eval/results/retrieval_<embedder>.json).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdm.retrieval import (  # noqa: E402
    DOCS_DIR, FastEmbedder, HashEmbedder, Hit, Index, chunk_documents, load_documents,
)

HERE = Path(__file__).resolve().parent
PAIRS_PATH = HERE / "retrieval_pairs.jsonl"
MODES = ("vector", "bm25", "hybrid")
THRESHOLDS = (None, 0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5)


def load_pairs(path: Path = PAIRS_PATH) -> list[dict]:
    """Each line: {"query": str, "relevant": [clause IDs], "note": str}."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def recall_at(hits: list[Hit], relevant: list[str], k: int = 5) -> float:
    found = {h.chunk.citation_id for h in hits[:k]}
    return len(found & set(relevant)) / len(relevant)


def reciprocal_rank(hits: list[Hit], relevant: list[str]) -> float:
    for h in hits:
        if h.chunk.citation_id in relevant:
            return 1.0 / h.rank
    return 0.0


def evaluate(index: Index, pairs: list[dict], mode: str, min_cosine: float | None = None, k: int = 5) -> dict:
    rows = []
    for p in pairs:
        hits = index.search(p["query"], k=k, mode=mode, min_cosine=min_cosine)
        rows.append({"query": p["query"], "recall": recall_at(hits, p["relevant"], k),
                     "rr": reciprocal_rank(hits, p["relevant"]), "returned": len(hits),
                     "precision": (sum(h.chunk.citation_id in p["relevant"] for h in hits) / len(hits)) if hits else 0.0,
                     "top": [h.chunk.citation_id for h in hits]})
    n = len(rows)
    return {"mode": mode, "min_cosine": min_cosine, "recall_at_5": sum(r["recall"] for r in rows) / n,
            "mrr": sum(r["rr"] for r in rows) / n, "mean_returned": sum(r["returned"] for r in rows) / n,
            "precision": sum(r["precision"] for r in rows) / n, "rows": rows}


def choose_threshold(sweep: list[dict]) -> dict:
    """The highest threshold whose hybrid recall@5 stays within 0.02 of no threshold."""
    base = next(s for s in sweep if s["min_cosine"] is None)["recall_at_5"]
    ok = [s for s in sweep if s["min_cosine"] is not None and s["recall_at_5"] >= base - 0.02]
    return max(ok, key=lambda s: s["min_cosine"]) if ok else next(s for s in sweep if s["min_cosine"] is None)


def write_report(embedder_name: str, n_chunks: int, n_docs: int, pairs: list[dict], results: list[dict],
                 sweep: list[dict], chosen: dict, path: Path) -> None:
    semantic = not embedder_name.startswith("hash")
    lines = ["# Retrieval evaluation", "",
             f"{len(pairs)} query-to-clause pairs written from the documents in `data/docs/` "
             f"({n_docs} documents, {n_chunks} chunks), in `eval/retrieval_pairs.jsonl`. "
             "Recall@5: share of a query's relevant clauses in the top 5. MRR: mean of 1 / rank of the first "
             "relevant clause (0 if none in the top 5). Superseded clauses count as wrong answers.", "",
             f"Embedder: `{embedder_name}`."]
    if not semantic:
        lines += ["", "**The vector and hybrid rows use the HashEmbedder** (hashed words, not a semantic model), "
                  "because the MiniLM download is blocked in the build environment (`docs/blocked.md`). BM25 is "
                  "real. Rerun with `--embedder fastembed` before presenting these numbers."]
    lines += ["", "| Mode | Recall@5 | MRR |", "|---|---|---|"]
    for r in results:
        lines.append(f"| {r['mode']} | {r['recall_at_5']:.2f} | {r['mrr']:.2f} |")
    if chosen["min_cosine"] is not None:
        lines.append(f"| hybrid, min_cosine {chosen['min_cosine']:.2f} (used by the pipeline) | "
                     f"{chosen['recall_at_5']:.2f} | {chosen['mrr']:.2f} |")
    lines += ["", "## Relevance threshold (hybrid, `min_cosine`)", "",
              "The threshold applies to the vector ranker: a chunk below it gets no vector rank. It can still come "
              "in through BM25, which only ranks chunks that hold a query word.", "",
              "| min_cosine | Recall@5 | MRR | Mean hits returned | Precision of returned hits |", "|---|---|---|---|---|"]
    for s in sweep:
        t = "none" if s["min_cosine"] is None else f"{s['min_cosine']:.2f}"
        lines.append(f"| {t} | {s['recall_at_5']:.2f} | {s['mrr']:.2f} | {s['mean_returned']:.1f} | {s['precision']:.2f} |")
    t = "none" if chosen["min_cosine"] is None else f"{chosen['min_cosine']:.2f}"
    lines += ["", f"Chosen: `min_cosine = {t}`, the highest threshold that keeps hybrid recall@5 within 0.02 of no "
              "threshold." + ("" if semantic else " With the HashEmbedder this choice does not carry over to MiniLM."), "",
              "## Misses (hybrid, no threshold)", "", "| Query | Relevant | Top 5 |", "|---|---|---|"]
    hybrid = next(r for r in results if r["mode"] == "hybrid")
    for row, p in zip(hybrid["rows"], pairs, strict=True):
        if row["recall"] < 1:
            lines.append(f"| {p['query']} | {', '.join(p['relevant'])} | {', '.join(row['top'])} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--embedder", choices=["hash", "fastembed"], default="hash")
    args = parser.parse_args(argv)
    docs = load_documents(DOCS_DIR)
    if not docs:
        print(f"No documents in {DOCS_DIR}.")
        return 1
    embedder = FastEmbedder() if args.embedder == "fastembed" else HashEmbedder()
    chunks = chunk_documents(docs)
    index = Index.build(chunks, embedder)
    pairs = load_pairs()
    known = {c.citation_id for c in chunks}
    if unknown := sorted({r for p in pairs for r in p["relevant"]} - known):
        print(f"Unknown clause IDs in the pairs: {', '.join(unknown)}")
        return 1
    results = [evaluate(index, pairs, mode) for mode in MODES]
    sweep = [evaluate(index, pairs, "hybrid", t) for t in THRESHOLDS]
    chosen = choose_threshold(sweep)
    write_report(embedder.name, len(chunks), len(docs), pairs, results, sweep, chosen, HERE / "retrieval.md")
    out = HERE / "results" / f"retrieval_{args.embedder}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"embedder": embedder.name, "results": results, "sweep": sweep,
                               "chosen_min_cosine": chosen["min_cosine"]}, indent=1) + "\n", encoding="utf-8")
    for r in results:
        print(f"{r['mode']:7} recall@5 {r['recall_at_5']:.2f}  MRR {r['mrr']:.2f}")
    print(f"chosen min_cosine: {chosen['min_cosine']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
