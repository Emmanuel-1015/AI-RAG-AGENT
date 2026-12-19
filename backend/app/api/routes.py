"""HTTP routes for the library and the study tools."""

from fastapi import APIRouter, File, UploadFile

from backend.app.config import get_settings
from backend.app.errors import AppError
from backend.app.ingestion.service import ingest_upload, remove_document
from backend.app.library import read_library
from backend.app.models.schemas import (
    ChatRequest,
    ChatResponse,
    ContradictionResponse,
    DocumentOut,
    FlashcardsResponse,
    HealthResponse,
    QuizResponse,
    StudyRequest,
    SummaryResponse,
)
from backend.app.ollama_status import has_model, probe_ollama
from backend.app.rag.generate import (
    answer_question,
    find_contradictions,
    make_flashcards,
    make_quiz,
    summarize,
)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    online, names = probe_ollama(settings)
    return HealthResponse(
        ollama=online,
        chat_model=settings.ollama_model,
        embed_model=settings.ollama_embed_model,
        chat_model_ready=online and has_model(names, settings.ollama_model),
        embed_model_ready=online and has_model(names, settings.ollama_embed_model),
        document_count=len(read_library(settings)),
    )


@router.get("/documents", response_model=list[DocumentOut])
def list_documents() -> list[DocumentOut]:
    return [DocumentOut(**item) for item in read_library(get_settings())]


@router.post("/documents", response_model=list[DocumentOut])
def upload_documents(files: list[UploadFile] = File(...)) -> list[DocumentOut]:
    if not files:
        raise AppError("Choose at least one PDF.")
    settings = get_settings()
    created: list[DocumentOut] = []
    for upload in files:
        data = upload.file.read()
        record = ingest_upload(settings, upload.filename or "document.pdf", data)
        created.append(DocumentOut(**record))
    return created


@router.delete("/documents/{doc_id}", response_model=DocumentOut)
def delete_document(doc_id: str) -> DocumentOut:
    record = remove_document(get_settings(), doc_id)
    return DocumentOut(**record)


@router.post("/chat", response_model=ChatResponse)
def chat(body: ChatRequest) -> ChatResponse:
    return answer_question(get_settings(), body.question, body.document_ids)


@router.post("/summary", response_model=SummaryResponse)
def summary(body: StudyRequest) -> SummaryResponse:
    return summarize(get_settings(), body.document_ids, body.focus)


@router.post("/flashcards", response_model=FlashcardsResponse)
def flashcards(body: StudyRequest) -> FlashcardsResponse:
    return make_flashcards(get_settings(), body.document_ids, body.focus)


@router.post("/quiz", response_model=QuizResponse)
def quiz(body: StudyRequest) -> QuizResponse:
    return make_quiz(get_settings(), body.document_ids, body.focus)


@router.post("/contradictions", response_model=ContradictionResponse)
def contradictions(body: StudyRequest) -> ContradictionResponse:
    return find_contradictions(get_settings(), body.document_ids, body.focus)
