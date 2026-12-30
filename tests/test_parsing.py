from backend.app.rag.parsing import (
    parse_cited_ids,
    parse_conflicts,
    parse_flashcards,
    parse_quiz,
    replace_citation_ids,
    strip_cited_line,
    topic_not_stated,
)
from backend.app.rag.types import Passage


def _passage(chunk_id: str) -> Passage:
    return Passage(chunk_id, "doc", "paper.pdf", 4, f"text for {chunk_id}")


def test_topic_not_stated_drops_unrelated_answers():
    assert topic_not_stated("NOT_STATED")
    assert topic_not_stated("NOT_STATED\nCITED: abc123p1n0")
    assert topic_not_stated("The passages do not contain this topic.")
    assert not topic_not_stated(
        "Cells divide [abc123p1n0]. The sample size is not stated.\nCITED: abc123p1n0"
    )


def test_cited_ids_keep_only_known_passages_in_order():
    text = "Cells divide [abc123p1n0]. Later work disagrees [missing].\nCITED: abc123p1n0, def456p2n1, no-such"
    known = {"abc123p1n0", "def456p2n1"}
    assert parse_cited_ids(text, known) == ["abc123p1n0", "def456p2n1"]
    assert parse_cited_ids("The proof uses def456p2n1 here.", known) == ["def456p2n1"]
    assert "CITED:" not in strip_cited_line(text)


def test_replace_citation_ids_with_filename_and_page():
    labels = {
        "abc123p1n0": "paper.pdf, page 4",
        "def456p2n1": "notes.pdf, page 2",
    }
    text = "Cells divide [abc123p1n0]. See also [abc123p1n0, def456p2n1] and (def456p2n1)."
    assert replace_citation_ids(text, labels) == (
        "Cells divide (paper.pdf, page 4). See also (paper.pdf, page 4) (notes.pdf, page 2) and (notes.pdf, page 2)."
    )
    assert replace_citation_ids("Keep [this note].", labels) == "Keep [this note]."
    assert replace_citation_ids("Bare abc123p1n0.", labels) == "Bare (paper.pdf, page 4)."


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
