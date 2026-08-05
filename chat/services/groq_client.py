"""
Thin client around the Groq chat completions API.

Kept isolated from views/prompt-building so it's easy to swap providers,
mock in tests, or add retries/caching later without touching call sites.
"""
import logging
import time
from dataclasses import dataclass
from typing import Optional

import requests
from django.conf import settings

logger = logging.getLogger("chat")


class GroqConfigError(Exception):
    """Raised when the Groq API key is missing/invalid."""


class GroqRequestError(Exception):
    """Raised for network failures, timeouts, or non-2xx responses."""


@dataclass
class GroqResponse:
    content: str
    latency_ms: int
    model: str


def get_ai_reply(messages: list[dict]) -> GroqResponse:
    """
    Send a chat completion request to Groq and return the assistant's reply.

    Raises GroqConfigError / GroqRequestError on failure -- callers are
    expected to catch these and degrade gracefully with a friendly message.
    """
    api_key = settings.GROQ_API_KEY
    if not api_key:
        raise GroqConfigError("GROQ_API_KEY is not configured on the server.")

    payload = {
        "model": settings.GROQ_MODEL,
        "messages": messages,
        "temperature": 0.4,
        "max_tokens": 700,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    start = time.monotonic()
    try:
        response = requests.post(
            settings.GROQ_API_URL,
            json=payload,
            headers=headers,
            timeout=settings.GROQ_TIMEOUT_SECONDS,
        )
    except requests.exceptions.Timeout as exc:
        logger.warning("Groq API timed out: %s", exc)
        raise GroqRequestError("The AI assistant took too long to respond. Please try again.") from exc
    except requests.exceptions.ConnectionError as exc:
        logger.warning("Groq API connection error: %s", exc)
        raise GroqRequestError("Could not reach the AI service. Please check your connection.") from exc
    except requests.exceptions.RequestException as exc:
        logger.warning("Groq API request failed: %s", exc)
        raise GroqRequestError("Something went wrong talking to the AI service.") from exc

    latency_ms = int((time.monotonic() - start) * 1000)

    if response.status_code == 401:
        raise GroqConfigError("Groq API key was rejected (401 Unauthorized). Check GROQ_API_KEY.")
    if response.status_code == 429:
        raise GroqRequestError("The AI assistant is receiving too many requests right now. Please try again shortly.")
    if response.status_code >= 400:
        logger.warning("Groq API returned %s: %s", response.status_code, response.text[:500])
        raise GroqRequestError("The AI service returned an unexpected error. Please try again.")

    data = response.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        logger.error("Unexpected Groq response shape: %s", data)
        raise GroqRequestError("Received an unexpected response from the AI service.") from exc

    return GroqResponse(content=content, latency_ms=latency_ms, model=settings.GROQ_MODEL)
