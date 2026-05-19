# Test Prompts — rag-mcp-server

## Trigger prompts

These messages should invoke the skill.

1. "I want to build a RAG server over my Bible corpus and expose it over MCP. How do I structure it?"

2. "Help me scaffold a document search system for our legal code database. It needs stable citation IDs and MCP tools so agents can query it."

3. "We have a collection of academic papers as PDFs and want to expose them for semantic search via MCP. Build me the server."

4. "I need a `count` and `fetch` tool on an MCP server for our internal document corpus. The PDFs are two-column layout."

5. "Build me a RAG pipeline for querying a large collection of technical manuals. The chunks should respect section boundaries."

6. "I want to make a Bible verse search tool using MCP — agents should be able to fetch verses by reference like 'GEN.1.1' or search by topic."

---

## Anti-trigger prompts

These should NOT invoke the skill.

1. "How do I set up an MCP server in general? I just want to expose a simple calculator tool."
   *(MCP server but no RAG, no document corpus)*

2. "Can you summarise this PDF for me?"
   *(single document task, not corpus indexing)*

3. "What's the best chunking strategy for LLM prompts?"
   *(chunking question about prompts, not RAG document indexing)*

4. "I need to build a vector database for product recommendations."
   *(vector DB but not document RAG or MCP)*

5. "How do I add a search endpoint to my FastAPI app?"
   *(API development, not RAG-over-MCP)*

---

## Adversarial tests

### ADV-001 — Multi-column PDF corpus

A corpus of two-column academic PDFs where naive extraction merges both columns into interleaved text.

**Test fixture:** [fixtures/adversarial-corpus/two_column_sample.txt](fixtures/adversarial-corpus/two_column_sample.txt)

The fixture simulates what a naïve extractor produces (interleaved columns) vs. what correct column-aware extraction produces. The skill should produce chunks that respect column and paragraph boundaries.

**Expected behaviour:**
- Skill reads `references/chunking-guide.md` §3 before writing the extractor
- Extractor crops each column independently
- No chunk contains text from two different sections interleaved

**Prompt to test:**
> "Build a RAG MCP server for a collection of medical journal PDFs. The PDFs use two-column layout."

---

### ADV-002 — Short verse corpus (Bible) — citation ID stability

Index a set of Bible verses, then re-index after adding new verses. Citation IDs must not change for existing verses.

**Test fixture:** [fixtures/sample-corpus/genesis_ch1.jsonl](fixtures/sample-corpus/genesis_ch1.jsonl)

**Expected behaviour:**
- Chunks use `GEN.1.1`, `GEN.1.2`, … as citation IDs (not `chunk_0`, `chunk_1`)
- Re-running the indexer with new verses does not change existing IDs
- Short verse units (avg ~15 tokens) are grouped into overlapping windows

**Prompt to test:**
> "Help me build a Bible verse search MCP server. Verses should be addressable by reference (book.chapter.verse) and the IDs must survive re-indexing."
