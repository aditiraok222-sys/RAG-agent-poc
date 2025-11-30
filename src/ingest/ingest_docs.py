# src/ingest/ingest_docs.py

from pathlib import Path
from typing import List, Dict
import json

from sentence_transformers import SentenceTransformer


# Folder where our raw documents live
DOCS_DIR = Path(__file__).resolve().parents[2] / "sample_docs"

# Where we will save a simple "vector store" file (embeddings + metadata)
VECTORSTORE_DIR = Path(__file__).resolve().parents[1] / "vectorstore"
VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)
EMBEDDINGS_PATH = VECTORSTORE_DIR / "embeddings.json"


def load_docs() -> List[Dict]:
    docs: List[Dict] = []
    if not DOCS_DIR.exists():
        print(f"[WARN] Docs directory does not exist: {DOCS_DIR}")
        return docs

    for p in sorted(DOCS_DIR.glob("*.txt")):
        text = p.read_text(encoding="utf-8", errors="ignore")
        docs.append({"doc_id": p.name, "text": text})
    return docs


def main() -> None:
    print(f"[INFO] Loading documents from: {DOCS_DIR}")
    docs = load_docs()
    print(f"[INFO] Found {len(docs)} documents")

    if not docs:
        print("[WARN] No documents found. Nothing to embed.")
        return

    print("[INFO] Loading embedding model...")
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

    all_records: List[Dict] = []
    for doc in docs:
        text = doc["text"]
        emb = model.encode([text], normalize_embeddings=True)[0].tolist()
        record = {
            "doc_id": doc["doc_id"],
            "text": text,
            "embedding": emb,
        }
        all_records.append(record)
        print(f"[OK] Ingested and embedded: {doc['doc_id']}")

    # Save everything into a simple JSON "vector store"
    with EMBEDDINGS_PATH.open("w", encoding="utf-8") as f:
        json.dump(all_records, f)

    print(f"[DONE] Saved {len(all_records)} embedded documents to {EMBEDDINGS_PATH}")


if __name__ == "__main__":
    main()
