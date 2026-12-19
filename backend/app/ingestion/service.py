"""Save a PDF, embed its pages, and record it in the library."""

import json
from uuid import uuid4

from backend.app.config import Settings
from backend.app.errors import AppError
from backend.app.ingestion.chunk import build_chunks
from backend.app.ingestion.pdf import extract_pages
from backend.app.library import (
    add_document,
    chunks_path,
    delete_document_files,
    safe_filename,
    upload_path,
    write_library,
    read_library,
)
from backend.app.rag.store import PaperIndex
from backend.app.rag.types import Passage


def ingest_upload(settings: Settings, filename: str, data: bytes, embed_model=None) -> dict:
    if len(data) > settings.max_upload_bytes:
        raise AppError(f"{safe_filename(filename)} is larger than 40 MB.")
    pages = extract_pages(data)
    if len(pages) > settings.max_pages:
        raise AppError(
            f"This PDF has more than {settings.max_pages} pages. Split it into smaller files."
        )
    display_name = safe_filename(filename)
    doc_id = uuid4().hex
    records = build_chunks(
        doc_id,
        display_name,
        pages,
        size=settings.chunk_size,
        overlap=settings.chunk_overlap,
    )
    if not records:
        raise AppError("No text found in this PDF. Scanned image PDFs are not supported.")
    passages = [Passage(**record) for record in records]
    index = PaperIndex(settings, embed_model=embed_model)
    index.add(passages)
    try:
        return add_document(settings, doc_id, display_name, data, pages, records)
    except Exception:
        index.delete([passage.chunk_id for passage in passages])
        _drop_partial(settings, doc_id)
        raise


def remove_document(settings: Settings, doc_id: str, embed_model=None) -> dict:
    path = chunks_path(settings, doc_id)
    chunk_ids: list[str] = []
    if path.exists():
        rows = json.loads(path.read_text(encoding="utf-8"))
        chunk_ids = [row["chunk_id"] for row in rows]
    PaperIndex(settings, embed_model=embed_model).delete(chunk_ids)
    record = delete_document_files(settings, doc_id)
    record.pop("chunk_ids", None)
    return record


def _drop_partial(settings: Settings, doc_id: str) -> None:
    pdf = upload_path(settings, doc_id)
    if pdf.exists():
        pdf.unlink()
    chunks = chunks_path(settings, doc_id)
    if chunks.exists():
        chunks.unlink()
    remaining = [item for item in read_library(settings) if item["id"] != doc_id]
    write_library(settings, remaining)
