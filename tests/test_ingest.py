import pymupdf
from fastapi.testclient import TestClient
from llama_index.core.embeddings.mock_embed_model import MockEmbedding

from backend.app.config import Settings
from backend.app.ingestion.service import ingest_upload, remove_document
from backend.app.library import read_library
from backend.app.rag.store import PaperIndex


class FakeEmbedding(MockEmbedding):
    """Every passage gets the same vector so the test checks filters, not ranking."""

    def __init__(self):
        super().__init__(embed_dim=8)


def _pdf(text: str) -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text, fontsize=11)
    data = document.tobytes()
    document.close()
    return data


def test_ingest_retrieves_only_the_selected_paper(tmp_path):
    settings = Settings(
        data_dir=str(tmp_path),
        chunk_size=180,
        chunk_overlap=20,
        top_k=4,
    )
    embed = FakeEmbedding()
    alpha = ingest_upload(
        settings,
        "alpha.pdf",
        _pdf("Mitochondria produce energy in the cell. " * 30),
        embed_model=embed,
    )
    beta = ingest_upload(
        settings,
        "beta.pdf",
        _pdf("The capital of France is Paris according to this note. " * 30),
        embed_model=embed,
    )
    index = PaperIndex(settings, embed_model=embed)
    found = index.search("energy", [alpha["id"]], top_k=4)
    assert found
    assert {item.doc_id for item in found} == {alpha["id"]}
    assert found[0].filename == "alpha.pdf"
    assert found[0].page >= 1
    assert "Mitochondria" in found[0].text

    remove_document(settings, beta["id"], embed_model=embed)
    assert [item["id"] for item in read_library(settings)] == [alpha["id"]]


def test_rejects_a_file_that_is_not_a_pdf():
    from backend.app.main import app

    client = TestClient(app)
    response = client.post(
        "/documents",
        files={"files": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400
    assert "PDF" in response.json()["detail"]


def test_rejects_a_blank_question():
    from backend.app.main import app

    client = TestClient(app)
    response = client.post("/chat", json={"question": "   "})
    assert response.status_code == 422
