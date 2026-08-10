import logging

import requests
from django.conf import settings

logger = logging.getLogger("assistant.ollama")


class OllamaUnavailable(Exception):
    pass


def chat(system_prompt: str, history: list[dict], user_message: str) -> str:
    """Calls the local Ollama chat API. `history` is a list of
    {"role": "user"|"assistant", "content": str} in chronological order."""
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    try:
        resp = requests.post(
            f"{settings.OLLAMA_URL}/api/chat",
            json={"model": settings.OLLAMA_MODEL, "messages": messages, "stream": False},
            timeout=120,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.exception("Ollama request failed")
        raise OllamaUnavailable(
            f"The local AI model ({settings.OLLAMA_MODEL}) is unavailable. "
            f"Make sure Ollama is running (`ollama serve`) and the model is pulled "
            f"(`ollama pull {settings.OLLAMA_MODEL}`)."
        ) from exc

    data = resp.json()
    return data.get("message", {}).get("content", "").strip()
