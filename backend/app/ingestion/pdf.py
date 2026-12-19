"""Extract text from a PDF, one string per page."""

import re

import pymupdf

from backend.app.errors import AppError


def clean_page(text: str) -> str:
    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pages(data: bytes) -> list[str]:
    if b"%PDF" not in data[:1024]:
        raise AppError("This file is not a PDF.")
    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise AppError("This file is not a readable PDF.") from exc
    try:
        if getattr(document, "needs_pass", False):
            raise AppError("This PDF is password protected.")
        return [clean_page(page.get_text("text")) for page in document]
    finally:
        document.close()
