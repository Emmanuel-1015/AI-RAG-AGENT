"""Call the local Ollama chat model through LlamaIndex."""

import logging

from backend.app.windows_compat import prefer_pure_python_sqlalchemy

prefer_pure_python_sqlalchemy()

from llama_index.core.llms import ChatMessage
from llama_index.llms.ollama import Ollama

from backend.app.config import Settings
from backend.app.errors import ModelError
from backend.app.ollama_status import ensure_models
from backend.app.rag.prompts import GROUNDED_SYSTEM

logger = logging.getLogger(__name__)


def complete(settings: Settings, user_prompt: str, system_prompt: str = GROUNDED_SYSTEM) -> str:
    ensure_models(settings, need_chat=True, need_embed=False)
    llm = Ollama(
        model=settings.ollama_model,
        base_url=settings.ollama_base_url,
        request_timeout=300.0,
        temperature=0.2,
        context_window=8192,
        additional_kwargs={"num_ctx": 8192},
    )
    try:
        response = llm.chat(
            [
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=user_prompt),
            ]
        )
    except Exception as exc:
        logger.exception("Ollama chat failed")
        raise ModelError(_friendly(settings, exc)) from exc
    text = (response.message.content or "").strip()
    if not text:
        raise ModelError("The model returned an empty response. Try again.")
    return text


def _friendly(settings: Settings, exc: Exception) -> str:
    message = str(exc).lower()
    if "connection" in message or "refused" in message or "10061" in message:
        return "Ollama is not running. Open the Ollama app and try again."
    if "not found" in message or "404" in message:
        return f"The chat model is not installed. Run ollama pull {settings.ollama_model}."
    return "The local model could not complete the request. Check that Ollama is running and try again."
