"""Build data/index/docs_index.json from data/docs/ with the local MiniLM embedder.

    uv run python scripts/build_index.py

The first run downloads all-MiniLM-L6-v2 into .cache/fastembed (about 90 MB).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdm.retrieval import DOCS_DIR, INDEX_PATH, FastEmbedder, Index, chunk_documents, load_documents  # noqa: E402


def main() -> int:
    docs = load_documents(DOCS_DIR)
    if not docs:
        print(f"No documents in {DOCS_DIR}; nothing to index.")
        return 0
    chunks = chunk_documents(docs)
    try:
        embedder = FastEmbedder()
    except ValueError as err:  # fastembed could not download or find the model
        print(f"Embedding model not available: {err}\nSee docs/blocked.md; no index written.")
        return 1
    index = Index.build(chunks, embedder)
    index.save(INDEX_PATH)
    superseded = sum(d.superseded for d in docs)
    print(f"Indexed {len(chunks)} chunks from {len(docs)} documents ({superseded} superseded) "
          f"into {INDEX_PATH.relative_to(Path(__file__).resolve().parents[1])}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
