"""API request and response shapes."""

from pydantic import BaseModel, Field, field_validator


class DocumentOut(BaseModel):
    id: str
    filename: str
    page_count: int
    chunk_count: int
    uploaded_at: str


class Citation(BaseModel):
    chunk_id: str
    filename: str
    page: int
    text: str
    cited: bool = False


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)
    document_ids: list[str] | None = None

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Enter a question.")
        return cleaned

    @field_validator("document_ids")
    @classmethod
    def document_ids_not_empty(cls, value: list[str] | None) -> list[str] | None:
        if value is not None and len(value) == 0:
            raise ValueError("Select at least one document.")
        return value


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]


class StudyRequest(BaseModel):
    document_ids: list[str] = Field(min_length=1)
    focus: str | None = None

    @field_validator("focus")
    @classmethod
    def clean_focus(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class SummaryResponse(BaseModel):
    summary: str
    citations: list[Citation]


class Flashcard(BaseModel):
    question: str
    answer: str
    citation: Citation | None = None


class FlashcardsResponse(BaseModel):
    cards: list[Flashcard]
    raw: str = ""


class QuizQuestion(BaseModel):
    question: str
    choices: list[str]
    correct_index: int
    citation: Citation | None = None


class QuizResponse(BaseModel):
    questions: list[QuizQuestion]
    raw: str = ""


class Conflict(BaseModel):
    claim_a: str
    claim_b: str
    citation_a: Citation | None = None
    citation_b: Citation | None = None


class ContradictionResponse(BaseModel):
    conflicts: list[Conflict]
    summary: str
    citations: list[Citation]


class HealthResponse(BaseModel):
    api: str = "ok"
    ollama: bool
    chat_model: str
    embed_model: str
    chat_model_ready: bool
    embed_model_ready: bool
    document_count: int
