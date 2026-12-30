"""Prompts that force the model to point at passage ids we can resolve."""

from backend.app.rag.types import Passage


def format_passages(passages: list[Passage], max_chars: int = 14000) -> str:
    kept: list[Passage] = []
    total = 0
    for passage in passages:
        if kept and total + len(passage.text) > max_chars:
            break
        kept.append(passage)
        total += len(passage.text)
    if not kept and passages:
        kept = passages[:1]
    blocks = [
        f"[{passage.chunk_id}] {passage.filename}, page {passage.page}\n{passage.text}"
        for passage in kept
    ]
    return "\n\n".join(blocks)


GROUNDED_SYSTEM = (
    "You are a careful research assistant. Use only the passages in the user message. "
    "Do not add facts from outside those passages. Each passage starts with an id in "
    "square brackets. When you use a passage, cite it by copying that id in square "
    "brackets. Never invent an id or a page number."
)


def chat_prompt(question: str, passages: list[Passage]) -> str:
    return (
        "Passages:\n"
        f"{format_passages(passages)}\n\n"
        f"Question: {question}\n\n"
        "Answer the question in prose only when the passages state the topic. "
        "Cite the passage ids you use, then end with a final line in this exact form: "
        "CITED: id1, id2\n"
        "If the passages do not state the topic of the question, reply with exactly "
        "NOT_STATED and nothing else. Do not cite any passage in that case."
    )


def summary_prompt(passages: list[Passage], focus: str | None) -> str:
    focus_line = f"Focus on this topic: {focus}\n\n" if focus else ""
    return (
        "Passages:\n"
        f"{format_passages(passages)}\n\n"
        f"{focus_line}"
        "Write a study summary with these markdown headings: Overview, Key findings, "
        "Methods and data, Limitations. Under each heading, use only what the passages "
        "support, and cite passage ids. If a heading has no support, write "
        "\"Not stated in the selected passages.\" "
        "End with a final line in this exact form: CITED: id1, id2"
    )


def flashcard_prompt(passages: list[Passage], focus: str | None) -> str:
    focus_line = f"Prefer cards about: {focus}\n\n" if focus else ""
    return (
        "Passages:\n"
        f"{format_passages(passages)}\n\n"
        f"{focus_line}"
        "Create up to 8 flashcards from these passages only. "
        "Use this format for every card, with each field on one line:\n"
        "CARD\n"
        "Q: question\n"
        "A: answer\n"
        "SOURCE: passage id without brackets\n"
    )


def quiz_prompt(passages: list[Passage], focus: str | None) -> str:
    focus_line = f"Prefer questions about: {focus}\n\n" if focus else ""
    return (
        "Passages:\n"
        f"{format_passages(passages)}\n\n"
        f"{focus_line}"
        "Write 5 multiple-choice questions that can be answered from these passages. "
        "Use this format for every question. Keep each choice on one line:\n"
        "QUESTION\n"
        "Q: question text\n"
        "A: first choice\n"
        "B: second choice\n"
        "C: third choice\n"
        "D: fourth choice\n"
        "CORRECT: A\n"
        "SOURCE: passage id without brackets\n"
        "The correct choice must be supported by the source passage. "
        "Do not use facts from outside the passages."
    )


def contradiction_prompt(passages: list[Passage], focus: str | None) -> str:
    focus_line = f"Look for disagreement about: {focus}\n\n" if focus else ""
    return (
        "Passages:\n"
        f"{format_passages(passages)}\n\n"
        f"{focus_line}"
        "Compare the passages. Report only direct disagreements, where two passages "
        "cannot both be true. Ignore differences in emphasis. "
        "For each disagreement use:\n"
        "CONFLICT\n"
        "A: first claim\n"
        "SOURCE_A: passage id without brackets\n"
        "B: conflicting claim\n"
        "SOURCE_B: passage id without brackets\n"
        "If there is no disagreement, output exactly NONE on the first line, "
        "then one sentence explaining that the passages do not conflict."
    )
