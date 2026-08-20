"""Google Gemini provider service.

Role in OpsPilot AI: alternative business recommendations, idea
evaluation, summarization, and operational suggestions.
Interchangeable with the other providers through ai_router.
"""
import os
import time

import httpx

from services.ai_exceptions import (
    NotConfiguredError, AuthenticationError, RateLimitError,
    QuotaExceededError, TimeoutErrorAI, NetworkErrorAI,
    InvalidResponseError, APIError,
)

PROVIDER_NAME = "gemini"


def is_configured() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def get_model() -> str:
    return os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")


async def generate(system_prompt: str, user_prompt: str, max_tokens: int = 900, temperature: float = 0.4) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise NotConfiguredError("Google Gemini API key is not configured.", PROVIDER_NAME)

    model = get_model()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    payload = {
        "contents": [
            {"role": "user", "parts": [{"text": user_prompt}]},
        ],
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "generationConfig": {
            "maxOutputTokens": max_tokens,
            "temperature": temperature,
        },
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}

    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
    except httpx.TimeoutException as e:
        raise TimeoutErrorAI("Gemini API request timed out.", PROVIDER_NAME) from e
    except httpx.RequestError as e:
        raise NetworkErrorAI(f"Network error contacting Gemini: {e}", PROVIDER_NAME) from e

    elapsed_ms = (time.perf_counter() - start) * 1000

    if resp.status_code in (401, 403):
        raise AuthenticationError("Gemini API key is invalid or unauthorized.", PROVIDER_NAME)
    if resp.status_code == 429:
        body = _safe_json(resp)
        msg = str(body).lower()
        if "quota" in msg:
            raise QuotaExceededError("Gemini quota has been exceeded.", PROVIDER_NAME)
        raise RateLimitError("Gemini rate limit reached. Please try again shortly.", PROVIDER_NAME)
    if resp.status_code >= 500:
        raise APIError(f"Gemini server error ({resp.status_code}).", PROVIDER_NAME)
    if resp.status_code >= 400:
        body = _safe_json(resp)
        msg = (body.get("error", {}) or {}).get("message", "Request rejected by Gemini.") if body else "Request rejected by Gemini."
        raise APIError(f"Gemini error: {msg}", PROVIDER_NAME)

    data = _safe_json(resp)
    try:
        candidates = data.get("candidates", [])
        if not candidates:
            reason = data.get("promptFeedback", {}).get("blockReason", "no candidates returned")
            raise InvalidResponseError(f"Gemini returned no content ({reason}).", PROVIDER_NAME)
        parts = candidates[0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts)
    except (KeyError, IndexError, TypeError):
        raise InvalidResponseError("Gemini returned an unexpected response format.", PROVIDER_NAME)

    if not text or not text.strip():
        raise InvalidResponseError("Gemini returned an empty response.", PROVIDER_NAME)

    return {"text": text.strip(), "response_time_ms": round(elapsed_ms, 1)}


def _safe_json(resp):
    try:
        return resp.json()
    except Exception:
        return {}
