from backend.app.rag.parsing import (
    parse_cited_ids,
    parse_conflicts,
    parse_flashcards,
    parse_quiz,
    strip_cited_line,
)
from backend.app.rag.types import Passage


def _passage(chunk_id: str) -> Passage:
    return Passage(chunk_id, "doc", "paper.pdf", 4, f"text for {chunk_id}")


def test_cited_ids_keep_only_known_passages_in_order():
    text = "Cells divide [abc123p1n0]. Later work disagrees [missing].\nCITED: abc123p1n0, def456p2n1, no-such"
    known = {"abc123p1n0", "def456p2n1"}
    assert parse_cited_ids(text, known) == ["abc123p1n0", "def456p2n1"]
    assert "CITED:" not in strip_cited_line(text)


def test_flashcards_and_quiz_bind_sources():
    passages = {
        "abc123p1n0": _passage("abc123p1n0"),
        "def456p2n1": _passage("def456p2n1"),
    }
    cards = parse_flashcards(
        "CARD\nQ: What splits?\nA: The cell.\nSOURCE: abc123p1n0\n",
        passages,
    )
    assert cards[0]["question"] == "What splits?"
    assert cards[0]["source"].chunk_id == "abc123p1n0"

    questions = parse_quiz(
        "QUESTION\nQ: Where?\nA: Here\nB: There\nC: Nowhere\nD: Everywhere\nCORRECT: B\nSOURCE: def456p2n1\n",
        passages,
    )
    assert questions[0]["correct_index"] == 1
    assert questions[0]["choices"][1] == "There"
    assert questions[0]["source"].page == 4


def test_conflicts_and_none():
    passages = {"abc123p1n0": _passage("abc123p1n0"), "def456p2n1": _passage("def456p2n1")}
    conflicts, note = parse_conflicts(
        "CONFLICT\nA: The yield rose.\nSOURCE_A: abc123p1n0\nB: The yield fell.\nSOURCE_B: def456p2n1\n",
        passages,
    )
    assert len(conflicts) == 1
    assert conflicts[0]["source_a"].chunk_id == "abc123p1n0"
    assert "1 disagreement" in note

    empty, none_note = parse_conflicts("NONE\nThe passages describe different samples.", passages)
    assert empty == []
    assert "different samples" in none_note
