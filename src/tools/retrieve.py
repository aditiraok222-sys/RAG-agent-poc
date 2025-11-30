# src/tools/retrieve.py

from pathlib import Path
from typing import List, Dict

import numpy as np
from sentence_transformers import SentenceTransformer

# Folder where our simple text docs live
DOCS_DIR = Path(__file__).resolve().parents[2] / "sample_docs"

_model = None
_docs_cache: List[Dict] | None = None
_doc_embeddings: np.ndarray | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _model


def _load_docs() -> List[Dict]:
    docs: List[Dict] = []
    if DOCS_DIR.exists():
        for p in DOCS_DIR.glob("*.txt"):
            text = p.read_text(encoding="utf-8", errors="ignore")
            docs.append({"doc_id": p.name, "text": text})
    return docs


def _ensure_index() -> None:
    global _docs_cache, _doc_embeddings
    if _docs_cache is None:
        _docs_cache = _load_docs()
        if not _docs_cache:
            _doc_embeddings = np.zeros((0, 384), dtype="float32")
            return
        model = _get_model()
        texts = [d["text"] for d in _docs_cache]
        emb = model.encode(texts, normalize_embeddings=True)
        _doc_embeddings = np.array(emb, dtype="float32")


def retrieve_chunks(query: str, top_k: int = 3) -> List[Dict]:
    """
    Simple retrieval utility:
    - loads all .txt documents from sample_docs
    - embeds them
    - computes cosine similarity with the query
    - returns top_k matches with scores and excerpts
    """
    _ensure_index()
    if _docs_cache is None or _doc_embeddings is None or len(_docs_cache) == 0:
        return []

    model = _get_model()
    q_emb = model.encode([query], normalize_embeddings=True)[0]
    scores = _doc_embeddings @ q_emb  # cosine similarity because vectors are normalised

    idxs = np.argsort(-scores)[:top_k]
    results: List[Dict] = []
    for i in idxs:
        i = int(i)
        d = _docs_cache[i]
        results.append(
            {
                "doc_id": d["doc_id"],
                "score": float(scores[i]),
                "text": d["text"],
            }
        )
    return results
