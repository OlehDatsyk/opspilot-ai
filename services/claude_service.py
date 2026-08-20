"""Anthropic Claude provider service.

Role in OpsPilot AI: long-form business analysis, document/meeting
analysis, strategic reasoning, and risk analysis. Interchangeable
with the other providers through ai_router.
"""
import os
import time

import httpx

from services.ai_exceptions import (
    NotConfiguredError, AuthenticationError, RateLimitError,
    QuotaExceededError, TimeoutErrorAI, NetworkErrorAI,
    InvalidResponseError, APIError,
)

PROVIDER_NAME = "claude"
API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"


def is_configured() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def get_model() -> str:
    return os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")


async def generate(system_prompt: str, user_prompt: str, max_tokens: int = 900, temperature: float = 0.4) -> dict:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise NotConfiguredError("Anthropic Claude API key is not configured.", PROVIDER_NAME)

    payload = {
        "model": get_model(),
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system_prompt,
        "messages": [
            {"role": "user", "content": user_prompt},
        ],
    }
    headers = {
        "x-api-key": api_key,
        "anthropic-version": ANTHROPIC_VERSION,
        "content-type": "application/json",
    }

    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(API_URL, json=payload, headers=headers)
    except httpx.TimeoutException as e:
        raise TimeoutErrorAI("Claude API request timed out.", PROVIDER_NAME) from e
    except httpx.RequestError as e:
        raise NetworkErrorAI(f"Network error contacting Claude: {e}", PROVIDER_NAME) from e

    elapsed_ms = (time.perf_counter() - start) * 1000

    if resp.status_code == 401:
        raise AuthenticationError("Claude API key is invalid or unauthorized.", PROVIDER_NAME)
    if resp.status_code == 429:
        raise RateLimitError("Claude rate limit reached. Please try again shortly.", PROVIDER_NAME)
    if resp.status_code == 529:
        raise APIError("Claude is temporarily overloaded.", PROVIDER_NAME)
    if resp.status_code >= 500:
        raise APIError(f"Claude server error ({resp.status_code}).", PROVIDER_NAME)
    if resp.status_code >= 400:
        body = _safe_json(resp)
        msg = (body.get("error", {}) or {}).get("message", "Request rejected by Claude.") if body else "Request rejected by Claude."
        if "credit" in msg.lower() or "quota" in msg.lower():
            raise QuotaExceededError("Claude quota/credits exhausted.", PROVIDER_NAME)
        raise APIError(f"Claude error: {msg}", PROVIDER_NAME)

    data = _safe_json(resp)
    try:
        parts = data["content"]
        text = "".join(p.get("text", "") for p in parts if p.get("type") == "text")
    except (KeyError, TypeError):
        raise InvalidResponseError("Claude returned an unexpected response format.", PROVIDER_NAME)

    if not text or not text.strip():
        raise InvalidResponseError("Claude returned an empty response.", PROVIDER_NAME)

    return {"text": text.strip(), "response_time_ms": round(elapsed_ms, 1)}


def _safe_json(resp):
    try:
        return resp.json()
    except Exception:
        return {}
