# Chunking Guide — RAG-over-MCP

## Table of contents
1. Why chunking strategy determines RAG quality
2. Boundary-aware chunking principles
3. Multi-column PDF extraction
4. Adversarial cases catalogue
5. Citation ID stability guarantee

---

## 1. Why chunking strategy determines RAG quality

Retrieval quality is ceiling-bounded by chunk quality. Even a perfect embedding model cannot retrieve a chunk that contains the right information if that information is split across two chunks or buried in noise from an adjacent section.

The two failure modes are:
- **Under-chunking**: chunks are too large, so the embedding averages over too much content and the relevant passage is diluted.
- **Over-chunking / mid-unit splits**: chunks cross natural boundaries, making citations ambiguous and breaking semantic coherence.

The goal is one chunk per natural unit. When units are too short or too long, apply the grouping and splitting rules in §2.

---

## 2. Boundary-aware chunking principles

### Identify the natural unit first

Before writing any chunking code, answer: *what is the smallest atomic unit in this corpus that has a stable address?*

| Corpus | Natural unit |
|--------|-------------|
| Bible | Verse (addressable as BOOK CHAPTER:VERSE) |
| Legal code | Section (§X.Y.Z) |
| Academic paper | Paragraph within a section |
| Technical manual | Numbered step or subsection |
| Novel | Paragraph (chapters are too large; sentences are too small) |

### Unit grouping (short units)

If the natural unit averages < 20 tokens, semantic search degrades because the embedding has too little context. Group consecutive units into windows:

```python
WINDOW_SIZE = 3  # units per chunk
STRIDE = 1       # how many units to advance per chunk (overlap)

def group_units(units, window=WINDOW_SIZE, stride=STRIDE):
    chunks = []
    for i in range(0, len(units), stride):
        window_units = units[i : i + window]
        if not window_units:
            break
        chunks.append(Chunk(
            text=" ".join(u.text for u in window_units),
            citation_id=window_units[0].citation_id,       # anchor to first unit
            covered_ids=[u.citation_id for u in window_units],
        ))
    return chunks
```

Always anchor the `citation_id` to the first unit in the window. When the user asks "where does this come from?", the first unit is the most natural answer.

### Unit splitting (long units)

If a unit exceeds 512 tokens (the typical transformer max), split at sentence boundaries:

```python
import re

SENTENCE_SPLIT_RE = re.compile(r'(?<=[.!?])\s+')

def split_unit(unit, max_tokens=400, tokenizer=None):
    sentences = SENTENCE_SPLIT_RE.split(unit.text)
    chunks, current, count = [], [], 0
    seq = 1

    for sent in sentences:
        tok_count = len(tokenizer.encode(sent)) if tokenizer else len(sent.split())
        if count + tok_count > max_tokens and current:
            chunks.append(Chunk(
                text=" ".join(current),
                citation_id=f"{unit.citation_id}-p{seq}",
                parent_id=unit.citation_id,
            ))
            seq += 1
            current, count = [], 0
        current.append(sent)
        count += tok_count

    if current:
        chunks.append(Chunk(
            text=" ".join(current),
            citation_id=f"{unit.citation_id}-p{seq}",
            parent_id=unit.citation_id,
        ))
    return chunks
```

Never split mid-sentence. The `-p1`, `-p2` suffix preserves the parent citation ID.

---

## 3. Multi-column PDF extraction

### The problem

Standard PDF text extraction tools (pdfplumber, PyMuPDF, pdfminer) read glyphs left-to-right across the full page bounding box. In a two-column layout this produces interleaved text from both columns:

```
# What you get with naive extraction:
"In the beginning God created the heavens and the earth. 2 Now the earth was formless
1 The Book of Genesis 2 covers the creation narrative..."
```

The second column's header lands mid-verse, breaking every chunk in the chapter.

### The fix: column-aware crop extraction

Before extracting text from a page, identify the column boundaries and crop each column independently:

```python
import pdfplumber

def extract_two_column_page(page):
    mid_x = page.width / 2
    left  = page.crop((0,       0, mid_x,        page.height))
    right = page.crop((mid_x,   0, page.width,   page.height))
    return left.extract_text() + "\n" + right.extract_text()
```

For documents with irregular column widths or more than two columns, use pdfplumber's `extract_words()` with spatial clustering to detect column boundaries automatically:

```python
def detect_column_boundaries(page, n_columns=2):
    words = page.extract_words()
    if not words:
        return []
    x_positions = sorted(set(round(w["x0"] / 10) * 10 for w in words))
    # Simple heuristic: large gaps in x_positions indicate column breaks
    gaps = [(x_positions[i+1] - x_positions[i], x_positions[i])
            for i in range(len(x_positions) - 1)]
    gaps.sort(reverse=True)
    boundaries = sorted(x for _, x in gaps[:n_columns - 1])
    return boundaries
```

### Running headers and footers

Headers/footers repeat on every page and will be extracted into every chunk. Strip them by:
1. Identifying the y-coordinate range of the header/footer region (typically top/bottom 7% of page height).
2. Using `page.crop((0, header_bottom, page.width, footer_top))` before extracting text.

### Hyphenated line breaks

PDF extraction often produces broken words at line ends: `"treat-\nment"`, `"pre-\nscription"`. Apply this post-processing step after extraction:

```python
import re
HYPHEN_BREAK_RE = re.compile(r'(\w+)-\n(\w+)')

def fix_hyphenation(text):
    return HYPHEN_BREAK_RE.sub(r'\1\2', text)
```

---

## 4. Adversarial cases catalogue

| Case | Symptom | Fix |
|------|---------|-----|
| Multi-column PDF | Text from column 2 interleaved in column 1 chunks | Crop each column independently before extracting |
| Table rows | Table row treated as a paragraph unit | Detect tables (pdfplumber `.extract_tables()`); treat each row as a keyed unit or the full table as one unit |
| Footnotes | Footnote text creates spurious chunks at page bottom | Detect footnote region (y > 90% of page height, smaller font size); strip or attach to parent unit |
| Running header/footer | Page title appears in every chunk | Crop header/footer region before extracting text |
| Hyphenated breaks | `"treat-\nment"` breaks word-level search | Apply `fix_hyphenation()` post-processing |
| Mid-sentence page break | Sentence split across pages | Buffer the trailing partial sentence from each page and prepend to the next |

---

## 5. Citation ID stability guarantee

Citation IDs must be **content-coordinate-derived**, not **index-position-derived**.

**Stable** (derives from the content's address in the corpus):
- `GEN.1.1` — Genesis, chapter 1, verse 1
- `§42.21.301` — part 42, chapter 21, section 301
- `arxiv-2301.07041:intro-p3` — paper ID + section + paragraph sequence

**Unstable** (derives from position in the index):
- `chunk_0042` — the 43rd chunk inserted
- `row_id_8821` — auto-increment database row

If you re-index after adding new documents, position-derived IDs change for existing chunks. Coordinate-derived IDs never change unless the underlying corpus is edited.

When using ChromaDB, set the document `id` to the `citation_id`:
```python
collection.upsert(
    ids=[chunk.citation_id],
    documents=[chunk.text],
    metadatas=[chunk.metadata],
    embeddings=[chunk.embedding],
)
```

`upsert` means re-running the indexer is idempotent: existing chunks are updated in place, not duplicated.
