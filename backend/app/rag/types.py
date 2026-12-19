"""A retrieved passage and the document it came from."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Passage:
    chunk_id: str
    doc_id: str
    filename: str
    page: int
    text: str
