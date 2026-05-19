"""
Boundary-aware chunker template — RAG-over-MCP.

Start here when implementing the chunker for a new corpus.
Adapt RawUnit, Chunk, and the chunking logic for your specific unit type.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterator

WINDOW_SIZE = 3      # units per chunk for short-unit corpora
STRIDE = 1           # overlap stride
MAX_TOKENS = 400     # split threshold for long-unit corpora


@dataclass
class RawUnit:
    """One natural unit extracted from the corpus."""
    citation_id: str           # stable, coordinate-derived ID (e.g. "GEN.1.1")
    text: str
    metadata: dict = field(default_factory=dict)


@dataclass
class Chunk:
    """A chunk ready for embedding and indexing."""
    citation_id: str           # stable ID (anchored to first unit, or with -pN suffix)
    text: str
    covered_ids: list[str] = field(default_factory=list)   # all units this chunk spans
    parent_id: str | None = None                           # set when splitting a long unit
    metadata: dict = field(default_factory=dict)


SENTENCE_SPLIT_RE = re.compile(r'(?<=[.!?])\s+')
HYPHEN_BREAK_RE = re.compile(r'(\w+)-\n(\w+)')


def fix_hyphenation(text: str) -> str:
    return HYPHEN_BREAK_RE.sub(r'\1\2', text)


def naive_token_count(text: str) -> int:
    """Approximate token count without a real tokenizer."""
    return len(text.split())


def split_long_unit(unit: RawUnit, max_tokens: int = MAX_TOKENS) -> list[Chunk]:
    """Split a unit that exceeds max_tokens at sentence boundaries."""
    sentences = SENTENCE_SPLIT_RE.split(unit.text)
    chunks: list[Chunk] = []
    current: list[str] = []
    count = 0
    seq = 1

    for sent in sentences:
        tok = naive_token_count(sent)
        if count + tok > max_tokens and current:
            chunks.append(Chunk(
                citation_id=f"{unit.citation_id}-p{seq}",
                text=" ".join(current),
                parent_id=unit.citation_id,
                metadata=unit.metadata,
            ))
            seq += 1
            current, count = [], 0
        current.append(sent)
        count += tok

    if current:
        chunks.append(Chunk(
            citation_id=f"{unit.citation_id}-p{seq}",
            text=" ".join(current),
            parent_id=unit.citation_id,
            metadata=unit.metadata,
        ))

    return chunks if len(chunks) > 1 else [
        Chunk(citation_id=unit.citation_id, text=unit.text, metadata=unit.metadata)
    ]


def group_short_units(
    units: list[RawUnit],
    window: int = WINDOW_SIZE,
    stride: int = STRIDE,
) -> list[Chunk]:
    """Group consecutive short units into overlapping windows."""
    chunks: list[Chunk] = []
    for i in range(0, len(units), stride):
        window_units = units[i : i + window]
        if not window_units:
            break
        chunks.append(Chunk(
            citation_id=window_units[0].citation_id,
            text=" ".join(u.text for u in window_units),
            covered_ids=[u.citation_id for u in window_units],
            metadata=window_units[0].metadata,
        ))
    return chunks


def chunk_corpus(units: list[RawUnit], max_tokens: int = MAX_TOKENS) -> Iterator[Chunk]:
    """
    Main chunking entry point.

    Strategy:
      - Very short units (< 20 tokens avg): group into windows.
      - Very long units (> max_tokens): split at sentence boundaries.
      - Everything else: one unit = one chunk.

    Adapt this heuristic for your corpus.
    """
    if not units:
        return

    avg_tokens = sum(naive_token_count(u.text) for u in units) / len(units)

    if avg_tokens < 20:
        yield from group_short_units(units)
        return

    for unit in units:
        unit.text = fix_hyphenation(unit.text)
        tok = naive_token_count(unit.text)
        if tok > max_tokens:
            yield from split_long_unit(unit, max_tokens)
        else:
            yield Chunk(
                citation_id=unit.citation_id,
                text=unit.text,
                covered_ids=[unit.citation_id],
                metadata=unit.metadata,
            )
