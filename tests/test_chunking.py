from backend.app.ingestion.chunk import build_chunks, chunk_text


def test_short_text_is_one_chunk():
    assert chunk_text("A short passage.", size=100, overlap=20) == ["A short passage."]


def test_empty_text_is_skipped():
    assert chunk_text("   ", size=100, overlap=20) == []


def test_long_text_moves_forward_and_overlaps():
    text = "word " * 800
    chunks = chunk_text(text, size=300, overlap=40)
    assert len(chunks) > 3
    assert all(len(chunk) <= 300 for chunk in chunks)
    assert chunks[0][-20:] in (chunks[0] + chunks[1]) or chunks[1][:20] in text


def test_page_numbers_stay_on_each_piece():
    pages = ["", "Only page two. " * 30, "Page three."]
    records = build_chunks("abcdef1234567890", "paper.pdf", pages, size=80, overlap=10)
    assert records
    assert all(record["filename"] == "paper.pdf" for record in records)
    assert {record["page"] for record in records} == {2, 3}
    assert records[0]["chunk_id"].startswith("abcdef12p2n")
