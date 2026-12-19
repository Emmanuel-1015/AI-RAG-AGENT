"""HTTP client for the Research Desk API."""

import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
API_URL = os.getenv("RESEARCH_API_URL", "http://127.0.0.1:8000").rstrip("/")


class APIError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def _detail(response: httpx.Response) -> str:
    try:
        body = response.json()
    except Exception:
        return response.text or "The request failed."
    detail = body.get("detail", "The request failed.") if isinstance(body, dict) else body
    if isinstance(detail, list):
        parts = []
        for item in detail:
            if isinstance(item, dict):
                parts.append(str(item.get("msg", item)))
            else:
                parts.append(str(item))
        return "; ".join(parts)
    return str(detail)


def _request(method: str, path: str, timeout: float, **kwargs):
    try:
        response = httpx.request(method, f"{API_URL}{path}", timeout=timeout, **kwargs)
    except httpx.ConnectError as exc:
        raise APIError(
            "The API is not running. In a second terminal, from the project folder, run: "
            ".venv\\Scripts\\python.exe -m uvicorn backend.app.main:app --port 8000"
        ) from exc
    except httpx.ReadTimeout as exc:
        raise APIError("The model took too long. Try a narrower question or fewer documents.") from exc
    if not response.is_success:
        raise APIError(_detail(response), response.status_code)
    if response.status_code == 204 or not response.content:
        return None
    return response.json()


def health() -> dict:
    return _request("GET", "/health", timeout=5)


def documents() -> list[dict]:
    return _request("GET", "/documents", timeout=15)


def upload(files: list[tuple[str, bytes]]) -> list[dict]:
    payload = [("files", (name, data, "application/pdf")) for name, data in files]
    return _request("POST", "/documents", timeout=900, files=payload)


def delete_document(doc_id: str) -> dict:
    return _request("DELETE", f"/documents/{doc_id}", timeout=60)


def chat(question: str, document_ids: list[str]) -> dict:
    return _request(
        "POST",
        "/chat",
        timeout=900,
        json={"question": question, "document_ids": document_ids},
    )


def study(path: str, document_ids: list[str], focus: str) -> dict:
    body = {"document_ids": document_ids}
    if focus.strip():
        body["focus"] = focus.strip()
    return _request("POST", path, timeout=900, json=body)
