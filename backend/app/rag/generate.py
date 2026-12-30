"""Question answering, summaries, flashcards, quizzes, and contradiction checks."""

from backend.app.config import Settings
from backend.app.library import load_passages, require_documents
from backend.app.models.schemas import (
    ChatResponse,
    Citation,
    Conflict,
    ContradictionResponse,
    Flashcard,
    FlashcardsResponse,
    QuizQuestion,
    QuizResponse,
    SummaryResponse,
)
from backend.app.rag.llm import complete
from backend.app.rag.parsing import (
    citation_label,
    parse_cited_ids,
    parse_conflicts,
    parse_flashcards,
    parse_quiz,
    replace_citation_ids,
    strip_cited_line,
    topic_not_stated,
)
from backend.app.rag.prompts import (
    chat_prompt,
    contradiction_prompt,
    flashcard_prompt,
    quiz_prompt,
    summary_prompt,
)
from backend.app.rag.sample import sample_passages
from backend.app.rag.store import PaperIndex
from backend.app.rag.types import Passage

OFF_TOPIC_ANSWER = "Topic not stated in the uploaded documents"


def answer_question(settings: Settings, question: str, document_ids: list[str] | None) -> ChatResponse:
    passages = _search(settings, question, document_ids, settings.top_k)
    if not passages:
        return ChatResponse(
            answer="I could not find any passages in the selected documents.",
            citations=[],
        )
    raw = complete(settings, chat_prompt(question, passages))
    if topic_not_stated(raw):
        return ChatResponse(answer=OFF_TOPIC_ANSWER, citations=[])
    cited = parse_cited_ids(raw, _ids(passages))
    answer = replace_citation_ids(strip_cited_line(raw), _labels(passages))
    return ChatResponse(answer=answer, citations=_citations(passages, cited))


def summarize(settings: Settings, document_ids: list[str], focus: str | None) -> SummaryResponse:
    passages = _study_passages(settings, document_ids, focus)
    if not passages:
        return SummaryResponse(summary="No text is stored for the selected documents.", citations=[])
    raw = complete(settings, summary_prompt(passages, focus))
    cited = parse_cited_ids(raw, _ids(passages))
    summary = replace_citation_ids(strip_cited_line(raw), _labels(passages))
    return SummaryResponse(summary=summary, citations=_citations(passages, cited))


def make_flashcards(settings: Settings, document_ids: list[str], focus: str | None) -> FlashcardsResponse:
    passages = _study_passages(settings, document_ids, focus)
    if not passages:
        return FlashcardsResponse(cards=[], raw="")
    raw = complete(settings, flashcard_prompt(passages, focus))
    by_id = {passage.chunk_id: passage for passage in passages}
    labels = _labels(passages)
    cards = [
        Flashcard(
            question=replace_citation_ids(item["question"], labels),
            answer=replace_citation_ids(item["answer"], labels),
            citation=_one(item["source"]),
        )
        for item in parse_flashcards(raw, by_id)
    ]
    return FlashcardsResponse(cards=cards, raw=raw)


def make_quiz(settings: Settings, document_ids: list[str], focus: str | None) -> QuizResponse:
    passages = _study_passages(settings, document_ids, focus)
    if not passages:
        return QuizResponse(questions=[], raw="")
    raw = complete(settings, quiz_prompt(passages, focus))
    by_id = {passage.chunk_id: passage for passage in passages}
    labels = _labels(passages)
    questions = [
        QuizQuestion(
            question=replace_citation_ids(item["question"], labels),
            choices=[replace_citation_ids(choice, labels) for choice in item["choices"]],
            correct_index=item["correct_index"],
            citation=_one(item["source"]),
        )
        for item in parse_quiz(raw, by_id)
    ]
    return QuizResponse(questions=questions, raw=raw)


def find_contradictions(
    settings: Settings, document_ids: list[str], focus: str | None
) -> ContradictionResponse:
    passages = _study_passages(settings, document_ids, focus)
    if not passages:
        return ContradictionResponse(
            conflicts=[],
            summary="No text is stored for the selected documents.",
            citations=[],
        )
    raw = complete(settings, contradiction_prompt(passages, focus))
    by_id = {passage.chunk_id: passage for passage in passages}
    found, note = parse_conflicts(raw, by_id)
    labels = _labels(passages)
    conflicts = [
        Conflict(
            claim_a=replace_citation_ids(item["claim_a"], labels),
            claim_b=replace_citation_ids(item["claim_b"], labels),
            citation_a=_one(item["source_a"]),
            citation_b=_one(item["source_b"]),
        )
        for item in found
    ]
    mentioned = set()
    for item in found:
        for source in (item["source_a"], item["source_b"]):
            if source is not None:
                mentioned.add(source.chunk_id)
    return ContradictionResponse(
        conflicts=conflicts,
        summary=note,
        citations=_citations(passages, mentioned),
    )


def _search(settings: Settings, query: str, document_ids: list[str] | None, limit: int) -> list[Passage]:
    documents = require_documents(settings, document_ids)
    return PaperIndex(settings).search(query, [item["id"] for item in documents], limit)


def _study_passages(settings: Settings, document_ids: list[str], focus: str | None) -> list[Passage]:
    documents = require_documents(settings, document_ids)
    ids = [item["id"] for item in documents]
    limit = settings.study_chunk_limit
    if focus:
        found = PaperIndex(settings).search(focus, ids, limit)
        if found:
            return found
    return sample_passages(load_passages(settings, ids), limit)


def _ids(passages: list[Passage]) -> set[str]:
    return {passage.chunk_id for passage in passages}


def _labels(passages: list[Passage]) -> dict[str, str]:
    return {passage.chunk_id: citation_label(passage.filename, passage.page) for passage in passages}


def _one(passage: Passage | None) -> Citation | None:
    if passage is None:
        return None
    return Citation(
        chunk_id=passage.chunk_id,
        filename=passage.filename,
        page=passage.page,
        text=passage.text,
        cited=True,
    )


def _citations(passages: list[Passage], cited_ids: list[str] | set[str]) -> list[Citation]:
    cited = set(cited_ids)
    return [
        Citation(
            chunk_id=passage.chunk_id,
            filename=passage.filename,
            page=passage.page,
            text=passage.text,
            cited=passage.chunk_id in cited,
        )
        for passage in passages
    ]
