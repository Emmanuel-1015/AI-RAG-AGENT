"""Parse model output into cited ids, cards, questions, and conflicts."""

import re

from backend.app.rag.types import Passage

_ID = r"[A-Za-z0-9_-]+"
_CITE_RE = re.compile(rf"\[({_ID})\]")
_FIELD_RE = re.compile(rf"(?im)^([A-Z_]+)\s*:\s*(.*)$")


def strip_cited_line(text: str) -> str:
    lines = [line for line in text.splitlines() if not line.strip().upper().startswith("CITED:")]
    return "\n".join(lines).strip()


def parse_cited_ids(text: str, known_ids: set[str]) -> list[str]:
    found: list[str] = []
    for match in _CITE_RE.finditer(text):
        found.append(match.group(1))
    for line in text.splitlines():
        if line.strip().upper().startswith("CITED:"):
            found.extend(re.findall(_ID, line.split(":", 1)[1]))
    ordered: list[str] = []
    for chunk_id in found:
        if chunk_id in known_ids and chunk_id not in ordered:
            ordered.append(chunk_id)
    return ordered


def _blocks(text: str, header: str) -> list[str]:
    parts = re.split(rf"(?im)^[ \t]*{re.escape(header)}[ \t]*$", text)
    return [part.strip() for part in parts[1:] if part.strip()]


def _fields(block: str) -> dict[str, str]:
    matches = list(_FIELD_RE.finditer(block))
    values: dict[str, str] = {}
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(block)
        extra = block[start:end].strip()
        first = match.group(2).strip()
        body = first if not extra else f"{first}\n{extra}".strip()
        values[match.group(1).upper()] = body
    return values


def _lookup(fields: dict[str, str], passages: dict[str, Passage], *keys: str) -> Passage | None:
    for key in keys:
        raw = fields.get(key, "")
        match = re.search(_ID, raw)
        if match and match.group(0) in passages:
            return passages[match.group(0)]
    return None


def parse_flashcards(text: str, passages: dict[str, Passage]) -> list[dict]:
    cards: list[dict] = []
    for block in _blocks(text, "CARD"):
        fields = _fields(block)
        question = fields.get("Q", "").strip()
        answer = fields.get("A", "").strip()
        if not question or not answer:
            continue
        source = _lookup(fields, passages, "SOURCE")
        cards.append({"question": question, "answer": answer, "source": source})
    return cards


def _choice(value: str) -> str:
    return re.sub(r"^[A-Da-d][.)]\s*", "", value).strip()


def parse_quiz(text: str, passages: dict[str, Passage]) -> list[dict]:
    questions: list[dict] = []
    for block in _blocks(text, "QUESTION"):
        fields = _fields(block)
        question = fields.get("Q", "").strip()
        choices = [_choice(fields.get(letter, "")) for letter in ("A", "B", "C", "D")]
        if not question or not all(choices):
            continue
        letter = fields.get("CORRECT", "").strip()[:1].upper()
        if letter not in {"A", "B", "C", "D"}:
            continue
        source = _lookup(fields, passages, "SOURCE")
        questions.append(
            {
                "question": question,
                "choices": choices,
                "correct_index": "ABCD".index(letter),
                "source": source,
            }
        )
    return questions


def parse_conflicts(text: str, passages: dict[str, Passage]) -> tuple[list[dict], str]:
    stripped = text.strip()
    if re.match(r"(?is)^NONE\b", stripped):
        note = re.sub(r"(?is)^NONE\b[:\-\s]*", "", stripped).strip()
        if not note:
            note = "The compared passages do not state conflicting claims."
        return [], note
    conflicts: list[dict] = []
    for block in _blocks(text, "CONFLICT"):
        fields = _fields(block)
        claim_a = fields.get("A", "").strip()
        claim_b = fields.get("B", "").strip()
        if not claim_a or not claim_b:
            continue
        conflicts.append(
            {
                "claim_a": claim_a,
                "claim_b": claim_b,
                "source_a": _lookup(fields, passages, "SOURCE_A", "SOURCEA"),
                "source_b": _lookup(fields, passages, "SOURCE_B", "SOURCEB"),
            }
        )
    if conflicts:
        note = f"Found {len(conflicts)} disagreement{'s' if len(conflicts) != 1 else ''} in the compared passages."
        return conflicts, note
    return [], "The compared passages do not state conflicting claims."
