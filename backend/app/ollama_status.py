"""Check whether Ollama and the configured models are available."""

import time

import httpx

from backend.app.config import Settings
from backend.app.errors import ModelError

_CACHE: dict[str, object] = {"at": 0.0, "names": None}


def has_model(names: list[str], wanted: str) -> bool:
    wanted = wanted.strip()
    if not wanted:
        return False
    for name in names:
        if name == wanted or name.startswith(f"{wanted}:") or name.startswith(f"{wanted}-"):
            return True
    return False


def probe_ollama(settings: Settings) -> tuple[bool, list[str]]:
    now = time.time()
    cached = _CACHE.get("names")
    if isinstance(cached, list) and now - float(_CACHE["at"]) < 10:
        return True, cached
    try:
        response = httpx.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags", timeout=2.0)
        response.raise_for_status()
        payload = response.json()
        names = [str(item.get("name", "")) for item in payload.get("models", [])]
    except Exception:
        return False, []
    _CACHE["at"] = now
    _CACHE["names"] = names
    return True, names


def ensure_models(settings: Settings, *, need_chat: bool = True, need_embed: bool = True) -> None:
    online, names = probe_ollama(settings)
    if not online:
        raise ModelError("Ollama is not running. Open the Ollama app and try again.")
    missing: list[str] = []
    if need_chat and not has_model(names, settings.ollama_model):
        missing.append(settings.ollama_model)
    if need_embed and not has_model(names, settings.ollama_embed_model):
        missing.append(settings.ollama_embed_model)
    if missing:
        pulls = " and ".join(f"ollama pull {name}" for name in missing)
        raise ModelError(f"A required model is not installed. Run {pulls}.")
