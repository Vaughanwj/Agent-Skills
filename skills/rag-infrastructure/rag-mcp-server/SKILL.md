---
name: rag-mcp-server
description: >
  Scaffolds a production-ready RAG-over-MCP server: boundary-aware chunking
  (verses, sections, paragraphs — never mid-unit), stable citation IDs that
  survive re-indexing, count/fetch MCP tools, column-aware PDF extraction.
  Use whenever building corpus search, document Q&A, a Bible/book search tool,
  or any system that needs to expose a document collection over MCP tools.
---

# RAG-over-MCP Server

This skill produces a working RAG server skeleton with an indexing pipeline, exposed over the Model Context Protocol (MCP). It is corpus-agnostic: the same scaffold handles Bible verses, legal documents, academic papers, technical manuals, or any structured text collection.

The two design constraints that separate this from a naïve RAG implementation are:

1. **Boundary-aware chunking** — chunks must respect the natural unit boundaries of the corpus (verses, sections, paragraphs, rows). A chunk that spans two units makes citations ambiguous and retrieval noisier.
2. **Stable citation IDs** — the ID assigned to a chunk must be derived from its content coordinates (e.g. `GEN.1.1` for Genesis 1:1, `§3.2.1` for a section), not from its position in the index. This means re-indexing the corpus does not invalidate existing citations.

Read [references/chunking-guide.md](references/chunking-guide.md) before making any decisions about chunk boundaries or citation ID schemes.

## When to apply

Apply this skill whenever the user wants to:
- Build a search or Q&A interface over a document corpus
- Expose documents to an AI agent via MCP tools
- Add RAG capabilities to an MCP server
- Index a Bible, book, legal code, technical spec, or similar structured text

## Inputs you need

Before scaffolding, establish:

1. **Corpus format** — what are the source documents? (PDF, plain text, XML, EPUB, database dump, JSON, CSV, …)
2. **Natural unit** — what is the smallest atomic unit? (verse, paragraph, section, row, page, …) Ask the user if it isn't obvious.
3. **Citation ID scheme** — how should a unit be addressed? (e.g. `BOOK.CHAPTER.VERSE`, `§section.subsection`, `doc-id:para-42`)
4. **Embedding model preference** — default to `sentence-transformers/all-MiniLM-L6-v2` (fast, local, no API cost) unless the user specifies otherwise.
5. **Vector store preference** — default to ChromaDB (file-based, no server required) unless the user has a preference.
6. **Multi-column PDF?** — if source is PDF, ask whether it uses multi-column layout. This changes extraction strategy significantly (see [references/chunking-guide.md](references/chunking-guide.md)).

## Procedure

### Step 1 — Set up the project

Generate this directory structure in the user's target directory:

```
rag-mcp-server/
├── indexer/
│   ├── __init__.py
│   ├── extract.py        # corpus extraction (PDF, text, XML, …)
│   ├── chunk.py          # boundary-aware chunker
│   └── embed.py          # embedding + ChromaDB ingest
├── server/
│   ├── __init__.py
│   └── mcp_server.py     # MCP server with count + fetch tools
├── requirements.txt
├── index.py              # CLI entry point: index a corpus
└── README.md
```

Use `scripts/server_template.py` as the base for `mcp_server.py` and `scripts/chunk_template.py` as the base for `chunk.py`. Adapt them to the actual corpus format and citation ID scheme.

### Step 2 — Build the extractor

The extractor's job is to produce a list of `RawUnit` objects, each with:
- `text`: the raw text of one natural unit
- `citation_id`: the stable identifier for this unit
- `metadata`: any additional fields useful for filtering (book, chapter, author, date, …)

For PDF corpora, read [references/chunking-guide.md](references/chunking-guide.md) §3 (multi-column extraction) before writing the extractor. Naïve `pdfplumber` extraction reads left-to-right across the full page width and merges columns incorrectly.

### Step 3 — Build the boundary-aware chunker

The chunker takes `RawUnit` objects and produces `Chunk` objects. For most corpora, one natural unit = one chunk. Deviations:
- If units are very short (< 20 tokens), group consecutive units into windows (e.g. verse triplets) but keep the citation ID of the first unit in the window and record all covered IDs in metadata.
- If units are very long (> 512 tokens), split at the next sentence boundary, append a sequence suffix to the citation ID (e.g. `§3.2.1-p1`, `§3.2.1-p2`), and record the parent ID.

Never split mid-sentence. Never let a chunk span a unit boundary without recording both IDs in metadata.

### Step 4 — Build the indexer

The indexer embeds each chunk and loads it into ChromaDB. Run `scripts/embed_and_index.py` as a starting point.

Important: use the `citation_id` as the ChromaDB document ID, not a sequential integer. This guarantees stability across re-indexing runs. If the same `citation_id` is re-indexed, ChromaDB's upsert semantics update the embedding without creating a duplicate.

### Step 5 — Build the MCP server

The MCP server exposes two tools:

**`count`** — returns the total number of indexed chunks, optionally filtered by metadata field.
```
count(filter: {book: "Genesis"}) -> {total: 1533}
```

**`fetch`** — retrieves chunks by citation ID or by semantic search query.
```
fetch(citation_id: "GEN.1.1") -> {text: "In the beginning...", citation_id: "GEN.1.1", ...}
fetch(query: "the creation of light", top_k: 5) -> [{...}, ...]
```

Use `scripts/server_template.py` as the starting point. Do not invent a different tool schema — the `count` + `fetch` interface is intentionally minimal and stable.

### Step 6 — Write a README for the generated server

The generated `README.md` should document: how to index a corpus, how to start the server, and how to use the `count` and `fetch` tools from an MCP client.

## Citation ID conventions

| Corpus type | Recommended scheme | Example |
|-------------|-------------------|---------|
| Bible / scripture | `BOOK.CHAPTER.VERSE` (book in uppercase 3-char abbrev) | `GEN.1.1` |
| Legal code / statute | `§part.chapter.section` | `§42.21.301` |
| Academic paper | `arxiv-id:section.paragraph` | `2301.07041:3.2` |
| Technical manual | `doc-slug:page-section` | `api-guide:auth-3` |
| Generic documents | `doc-id:unit-N` | `doc-42:para-7` |

If the corpus has its own established citation system, use it verbatim. Stability matters more than elegance.

## Adversarial chunking cases to handle

Read [references/chunking-guide.md](references/chunking-guide.md) §4 for full details. Summary of traps:

- **Multi-column PDFs**: reading across the full page width merges column text. Extract each column independently by cropping the page vertically before extracting text.
- **Tables**: a table row is not a paragraph. Treat each row as a unit or represent the full table as a single unit with a structured citation ID.
- **Footnotes/endnotes**: footnote text typically appears at the bottom of the page but belongs to a specific unit. Strip or attach to the parent unit — do not treat as a separate unit.
- **Running headers/footers**: strip them; they repeat on every page and pollute every chunk if left in.
- **Hyphenated line breaks**: PDF extraction often produces `"treat-\nment"` — apply a post-processing step to rejoin hyphenated words.
