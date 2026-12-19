from backend.app.rag.sample import even_sample, sample_passages
from backend.app.rag.types import Passage


def _passage(doc_id: str, index: int) -> Passage:
    return Passage(f"{doc_id}-{index}", doc_id, f"{doc_id}.pdf", index + 1, "text")


def test_even_sample_covers_the_ends():
    picked = even_sample(list(range(10)), 4)
    assert picked[0] == 0
    assert picked[-1] == 9
    assert len(picked) == 4


def test_sample_keeps_each_document():
    passages = [_passage("a", i) for i in range(6)] + [_passage("b", i) for i in range(2)]
    picked = sample_passages(passages, 4)
    docs = {item.doc_id for item in picked}
    assert docs == {"a", "b"}
    assert len(picked) == 4
