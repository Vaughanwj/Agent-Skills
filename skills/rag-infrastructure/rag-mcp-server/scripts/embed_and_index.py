"""
Embedding and ChromaDB ingestion script — RAG-over-MCP.

Usage:
  python embed_and_index.py --chunks chunks.jsonl --db ./chroma_db --collection corpus

Input: JSONL file where each line is a Chunk dict:
  {"citation_id": "GEN.1.1", "text": "In the beginning...", "metadata": {...}}

Output: Populated ChromaDB collection.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import chromadb
from sentence_transformers import SentenceTransformer

EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE = 128


def load_chunks(path: Path) -> list[dict[str, Any]]:
    chunks = []
    with path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                chunks.append(json.loads(line))
            except json.JSONDecodeError as exc:
                print(f"WARNING: line {lineno} is not valid JSON — skipping. ({exc})", file=sys.stderr)
    return chunks


def ingest(chunks: list[dict[str, Any]], collection: chromadb.Collection, embedder: SentenceTransformer) -> None:
    total = len(chunks)
    for batch_start in range(0, total, BATCH_SIZE):
        batch = chunks[batch_start : batch_start + BATCH_SIZE]
        texts = [c["text"] for c in batch]
        ids = [c["citation_id"] for c in batch]
        metadatas = [c.get("metadata", {}) for c in batch]

        embeddings = embedder.encode(texts, show_progress_bar=False).tolist()

        collection.upsert(
            ids=ids,
            documents=texts,
            metadatas=metadatas,
            embeddings=embeddings,
        )
        end = min(batch_start + BATCH_SIZE, total)
        print(f"Indexed {end}/{total} chunks", end="\r", flush=True)

    print(f"\nDone. {total} chunks indexed into '{collection.name}'.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Embed and index chunks into ChromaDB.")
    parser.add_argument("--chunks", required=True, type=Path, help="JSONL file of Chunk objects")
    parser.add_argument("--db", default="./chroma_db", type=Path, help="ChromaDB persistent directory")
    parser.add_argument("--collection", default="corpus", help="Collection name")
    parser.add_argument("--model", default=EMBED_MODEL, help="Sentence-transformers model name")
    args = parser.parse_args()

    if not args.chunks.exists():
        print(f"ERROR: {args.chunks} not found", file=sys.stderr)
        sys.exit(1)

    print(f"Loading chunks from {args.chunks}...")
    chunks = load_chunks(args.chunks)
    if not chunks:
        print("ERROR: no chunks found", file=sys.stderr)
        sys.exit(1)
    print(f"Loaded {len(chunks)} chunks.")

    print(f"Loading embedding model '{args.model}'...")
    embedder = SentenceTransformer(args.model)

    client = chromadb.PersistentClient(path=str(args.db))
    collection = client.get_or_create_collection(args.collection)

    ingest(chunks, collection, embedder)


if __name__ == "__main__":
    main()
