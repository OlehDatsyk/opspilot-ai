"""OpenAI provider service.

Role in OpsPilot AI: business planning, task prioritization,
structured recommendations, KPI analysis, and the default operations
assistant. Interchangeable with the other providers through ai_router.
"""
import os
import time

import httpx

from services.ai_exceptions import (
    NotConfiguredError, AuthenticationError, RateLimitError,
    QuotaExceededError, TimeoutErrorAI, NetworkErrorAI,
    InvalidResponseError, APIError,
)

PROVIDER_NAME = "openai"
API_URL = "https://api.openai.com/v1/chat/completions"


def is_configured() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def get_model() -> str:
    return os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


async def generate(system_prompt: str, user_prompt: str, max_tokens: int = 900, temperature: float = 0.4) -> dict:
    """Returns {"text": str, "response_time_ms": float}. Raises AIProviderError subclasses."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise NotConfiguredError("OpenAI API key is not configured.", PROVIDER_NAME)

    payload = {
        "model": get_model(),
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(API_URL, json=payload, headers=headers)
    except httpx.TimeoutException as e:
        raise TimeoutErrorAI("OpenAI API request timed out.", PROVIDER_NAME) from e
    except httpx.RequestError as e:
        raise NetworkErrorAI(f"Network error contacting OpenAI: {e}", PROVIDER_NAME) from e

    elapsed_ms = (time.perf_counter() - start) * 1000

    if resp.status_code == 401:
        raise AuthenticationError("OpenAI API key is invalid or unauthorized.", PROVIDER_NAME)
    if resp.status_code == 429:
        body = _safe_json(resp)
        err_msg = (body.get("error", {}) or {}).get("message", "").lower() if body else ""
        if "quota" in err_msg:
            raise QuotaExceededError("OpenAI quota has been exceeded.", PROVIDER_NAME)
        raise RateLimitError("OpenAI rate limit reached. Please try again shortly.", PROVIDER_NAME)
    if resp.status_code >= 500:
        raise APIError(f"OpenAI server error ({resp.status_code}).", PROVIDER_NAME)
    if resp.status_code >= 400:
        body = _safe_json(resp)
        msg = (body.get("error", {}) or {}).get("message", "Request rejected by OpenAI.") if body else "Request rejected by OpenAI."
        raise APIError(f"OpenAI error: {msg}", PROVIDER_NAME)

    data = _safe_json(resp)
    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise InvalidResponseError("OpenAI returned an unexpected response format.", PROVIDER_NAME)

    if not text or not text.strip():
        raise InvalidResponseError("OpenAI returned an empty response.", PROVIDER_NAME)

    return {"text": text.strip(), "response_time_ms": round(elapsed_ms, 1)}


def _safe_json(resp):
    try:
        return resp.json()
    except Exception:
        return {}
