"""JSON catalog of uploaded papers and the passages cut from them."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from backend.app.config import Settings
from backend.app.errors import AppError, NotFound
from backend.app.rag.types import Passage


def safe_filename(name: str) -> str:
    base = Path(name or "document.pdf").name
    base = re.sub(r"[^\w.\- ]", "_", base).strip(" .")
    if not base:
        base = "document.pdf"
    if not base.lower().endswith(".pdf"):
        base += ".pdf"
    return base[:180]


def _root(settings: Settings) -> Path:
    path = settings.resolved_data_dir()
    path.mkdir(parents=True, exist_ok=True)
    return path


def library_path(settings: Settings) -> Path:
    return _root(settings) / "library.json"


def upload_path(settings: Settings, doc_id: str) -> Path:
    folder = _root(settings) / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{doc_id}.pdf"


def chunks_path(settings: Settings, doc_id: str) -> Path:
    folder = _root(settings) / "chunks"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{doc_id}.json"


def read_library(settings: Settings) -> list[dict]:
    path = library_path(settings)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AppError("The document library file is damaged.") from exc
    if not isinstance(data, list):
        raise AppError("The document library file is damaged.")
    return data


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def write_library(settings: Settings, documents: list[dict]) -> None:
    _write_json(library_path(settings), documents)


def require_documents(settings: Settings, document_ids: list[str] | None) -> list[dict]:
    documents = read_library(settings)
    if not documents:
        raise AppError("Upload a PDF before asking a question.")
    if document_ids is None:
        return documents
    by_id = {item["id"]: item for item in documents}
    missing = [doc_id for doc_id in document_ids if doc_id not in by_id]
    if missing:
        raise NotFound("One of the selected documents is no longer in the library.")
    return [by_id[doc_id] for doc_id in document_ids]


def load_passages(settings: Settings, document_ids: list[str] | None = None) -> list[Passage]:
    documents = require_documents(settings, document_ids) if document_ids else read_library(settings)
    if document_ids is None:
        documents = read_library(settings)
    passages: list[Passage] = []
    for document in documents:
        path = chunks_path(settings, document["id"])
        if not path.exists():
            continue
        rows = json.loads(path.read_text(encoding="utf-8"))
        for row in rows:
            passages.append(
                Passage(
                    chunk_id=row["chunk_id"],
                    doc_id=document["id"],
                    filename=document["filename"],
                    page=int(row["page"]),
                    text=row["text"],
                )
            )
    return passages


def add_document(
    settings: Settings,
    doc_id: str,
    filename: str,
    pdf_bytes: bytes,
    pages: list[str],
    chunks: list[dict],
) -> dict:
    record = {
        "id": doc_id,
        "filename": filename,
        "page_count": len(pages),
        "chunk_count": len(chunks),
        "uploaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    upload_path(settings, doc_id).write_bytes(pdf_bytes)
    stored_chunks = [
        {"chunk_id": item["chunk_id"], "page": item["page"], "text": item["text"]}
        for item in chunks
    ]
    _write_json(chunks_path(settings, doc_id), stored_chunks)
    documents = read_library(settings)
    documents.append(record)
    write_library(settings, documents)
    return record


def delete_document_files(settings: Settings, doc_id: str) -> dict:
    documents = read_library(settings)
    record = next((item for item in documents if item["id"] == doc_id), None)
    if record is None:
        raise NotFound("That document is not in the library.")
    chunk_ids: list[str] = []
    path = chunks_path(settings, doc_id)
    if path.exists():
        rows = json.loads(path.read_text(encoding="utf-8"))
        chunk_ids = [row["chunk_id"] for row in rows]
        path.unlink()
    pdf = upload_path(settings, doc_id)
    if pdf.exists():
        pdf.unlink()
    write_library(settings, [item for item in documents if item["id"] != doc_id])
    record = dict(record)
    record["chunk_ids"] = chunk_ids
    return record
