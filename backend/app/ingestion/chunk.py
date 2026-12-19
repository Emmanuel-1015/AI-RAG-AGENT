"""Turn PDF page text into overlapping passages."""

import re


def chunk_text(text: str, size: int = 1200, overlap: int = 200) -> list[str]:
    """Split text into chunks that share a short overlap and always move forward."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= size:
        return [cleaned]

    overlap = min(max(overlap, 0), size // 3)
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + size)
        if end < len(cleaned):
            split = cleaned.rfind(" ", start + size // 2, end)
            if split != -1:
                end = split
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        next_start = end - overlap
        if next_start <= start:
            next_start = end
        start = next_start
    return chunks


def build_chunks(
    doc_id: str,
    filename: str,
    pages: list[str],
    size: int = 1200,
    overlap: int = 200,
) -> list[dict]:
    """Build citation-ready chunk records. Page numbers stay with every piece."""
    short = doc_id[:8]
    records: list[dict] = []
    index = 0
    for page_number, page_text in enumerate(pages, start=1):
        for piece in chunk_text(page_text, size=size, overlap=overlap):
            records.append(
                {
                    "chunk_id": f"{short}p{page_number}n{index}",
                    "doc_id": doc_id,
                    "filename": filename,
                    "page": page_number,
                    "text": piece,
                }
            )
            index += 1
    return records
