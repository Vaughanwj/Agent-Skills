"""
MCP server template — RAG-over-MCP.

Exposes two tools:
  count  -- total chunks in the index, with optional metadata filter
  fetch  -- retrieve by citation_id or by semantic search query

Adapt COLLECTION_NAME and DB_PATH for your corpus before using.
"""
from __future__ import annotations

import json
import sys
from typing import Any

import chromadb
from sentence_transformers import SentenceTransformer

# ── configuration ──────────────────────────────────────────────────────────────
COLLECTION_NAME = "corpus"          # change to your collection name
DB_PATH = "./chroma_db"             # path to the ChromaDB persistent directory
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_TOP_K = 5
# ──────────────────────────────────────────────────────────────────────────────

_client: chromadb.Client | None = None
_collection: chromadb.Collection | None = None
_embedder: SentenceTransformer | None = None


def _get_collection() -> chromadb.Collection:
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=DB_PATH)
        _collection = _client.get_collection(COLLECTION_NAME)
    return _collection


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(EMBED_MODEL)
    return _embedder


# ── tool implementations ───────────────────────────────────────────────────────

def tool_count(filter: dict[str, Any] | None = None) -> dict[str, int]:
    """Return total number of indexed chunks, optionally filtered by metadata."""
    col = _get_collection()
    if filter:
        results = col.get(where=filter, include=[])
        return {"total": len(results["ids"])}
    return {"total": col.count()}


def tool_fetch(
    citation_id: str | None = None,
    query: str | None = None,
    top_k: int = DEFAULT_TOP_K,
    filter: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """
    Fetch chunks by citation_id (exact) or by semantic query (top_k results).
    Exactly one of citation_id or query must be provided.
    """
    col = _get_collection()

    if citation_id is not None:
        result = col.get(ids=[citation_id], include=["documents", "metadatas"])
        if not result["ids"]:
            return []
        return [
            {
                "citation_id": result["ids"][0],
                "text": result["documents"][0],
                "metadata": result["metadatas"][0],
            }
        ]

    if query is not None:
        embedder = _get_embedder()
        query_embedding = embedder.encode(query).tolist()
        kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if filter:
            kwargs["where"] = filter
        results = col.query(**kwargs)
        return [
            {
                "citation_id": cid,
                "text": doc,
                "metadata": meta,
                "distance": dist,
            }
            for cid, doc, meta, dist in zip(
                results["ids"][0],
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            )
        ]

    raise ValueError("Provide either citation_id or query, not neither.")


# ── MCP wire protocol (stdio JSON-RPC) ────────────────────────────────────────

TOOLS = {
    "count": {
        "description": "Return total indexed chunks, optionally filtered by metadata.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "object",
                    "description": "ChromaDB where-clause for metadata filtering.",
                },
            },
        },
    },
    "fetch": {
        "description": "Retrieve chunks by citation_id or by semantic query.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "citation_id": {"type": "string", "description": "Exact citation ID to retrieve."},
                "query": {"type": "string", "description": "Semantic search query."},
                "top_k": {"type": "integer", "default": 5},
                "filter": {"type": "object", "description": "Metadata filter."},
            },
        },
    },
}


def handle_request(request: dict[str, Any]) -> dict[str, Any]:
    method = request.get("method")
    req_id = request.get("id")

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "rag-mcp-server", "version": "1.0.0"},
            },
        }

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": [
                    {"name": name, **spec} for name, spec in TOOLS.items()
                ]
            },
        }

    if method == "tools/call":
        tool_name = request["params"]["name"]
        args = request["params"].get("arguments", {})
        try:
            if tool_name == "count":
                result = tool_count(**args)
            elif tool_name == "fetch":
                result = tool_fetch(**args)
            else:
                raise ValueError(f"Unknown tool: {tool_name}")
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(result)}]},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(exc)},
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError as exc:
            print(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}))
            continue
        response = handle_request(request)
        print(json.dumps(response), flush=True)


if __name__ == "__main__":
    main()
