from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Chunk:
    doc_id: str
    chunk_idx: int
    text: str
    page_num: int = 0


def chunk_text(
    text: str,
    doc_id: str,
    chunk_size: int = 512,
    overlap: int = 128,
    page_num: int = 0,
) -> list:
    if not text or not text.strip():
        return []

    if overlap >= chunk_size:
        overlap = chunk_size // 4

    chunks = []
    start = 0
    idx = 0

    while start < len(text):
        end = start + chunk_size
        chunk_text_slice = text[start:end]

        if chunk_text_slice.strip():
            chunks.append(
                Chunk(
                    doc_id=doc_id,
                    chunk_idx=idx,
                    text=chunk_text_slice,
                    page_num=page_num,
                )
            )
            idx += 1

        if end >= len(text):
            break

        start = end - overlap

    return chunks
