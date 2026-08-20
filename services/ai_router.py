"""AI Provider Router

Central place that decides which AI provider handles a given
operation, and transparently falls back to another configured
provider if the first choice fails for any reason (missing key,
timeout, rate limit, quota, network error, invalid response).

The frontend is only ever told the provider name and whether a
fallback occurred - never any credentials.
"""
import json
import os
import re
from datetime import datetime, timezone
from typing import Optional

from services import openai_service, claude_service, gemini_service
from services.ai_exceptions import AIProviderError, NotConfiguredError
from models.ai_log import AILog

PROVIDERS = {
    "openai": openai_service,
    "claude": claude_service,
    "gemini": gemini_service,
}

PROVIDER_LABELS = {
    "openai": "OpenAI",
    "claude": "Claude",
    "gemini": "Gemini",
}

# Each business operation has a preferred provider order. This gives every
# provider a distinct "role" while keeping all three interchangeable -
# if the preferred provider is unavailable, the router moves down the list.
ROLE_PREFERENCE = {
    "task_prioritize": ["openai", "claude", "gemini"],
    "project_review": ["claude", "openai", "gemini"],
    "workload_analysis": ["openai", "gemini", "claude"],
    "meeting_analysis": ["claude", "gemini", "openai"],
    "kpi_analysis": ["openai", "claude", "gemini"],
    "risk_analysis": ["claude", "openai", "gemini"],
    "idea_evaluation": ["gemini", "openai", "claude"],
    "assistant": ["openai", "claude", "gemini"],
    "automation": ["claude", "openai", "gemini"],
}

DEFAULT_ORDER = ["openai", "claude", "gemini"]


class AllProvidersUnavailableError(Exception):
    def __init__(self, attempts):
        self.attempts = attempts
        summary = "; ".join(f"{PROVIDER_LABELS[a['provider']]}: {a['message']}" for a in attempts)
        super().__init__(f"All configured AI providers failed. {summary}")


def get_provider_status() -> dict:
    """Returns configuration status for every provider (no secrets)."""
    return {
        "openai": {
            "name": "OpenAI",
            "configured": openai_service.is_configured(),
            "model": openai_service.get_model(),
            "roles": ["Business planning", "Task prioritization", "KPI analysis"],
        },
        "claude": {
            "name": "Claude",
            "configured": claude_service.is_configured(),
            "model": claude_service.get_model(),
            "roles": ["Long-form business analysis", "Strategic reasoning", "Risk analysis"],
        },
        "gemini": {
            "name": "Gemini",
            "configured": gemini_service.is_configured(),
            "model": gemini_service.get_model(),
            "roles": ["Idea evaluation", "Summarization", "Operational suggestions"],
        },
    }


def _build_order(operation: str, requested_provider: Optional[str], auto_fallback: bool) -> list:
    role_order = ROLE_PREFERENCE.get(operation, DEFAULT_ORDER)

    if not requested_provider or requested_provider == "automatic":
        order = list(role_order)
    elif requested_provider in PROVIDERS:
        if auto_fallback:
            order = [requested_provider] + [p for p in role_order if p != requested_provider]
        else:
            order = [requested_provider]
    else:
        order = list(role_order)

    return order


async def run_ai(
    db,
    operation: str,
    system_prompt: str,
    user_prompt: str,
    requested_provider: Optional[str] = None,
    max_tokens: int = 900,
) -> dict:
    """Runs an AI operation with automatic fallback.

    Returns a dict:
      {
        "text": "...",
        "provider": "claude",
        "provider_label": "Claude",
        "fallback_used": True/False,
        "original_provider": "openai",
        "attempts": [...],
      }

    Raises AllProvidersUnavailableError if every configured/attempted
    provider fails.
    """
    auto_fallback = os.environ.get("AUTO_FALLBACK", "true").lower() != "false"
    order = _build_order(operation, requested_provider, auto_fallback)

    attempts = []
    first_attempted = None

    for provider_key in order:
        service = PROVIDERS[provider_key]

        if not service.is_configured():
            attempts.append({
                "provider": provider_key,
                "success": False,
                "message": f"{PROVIDER_LABELS[provider_key]} is not configured (no API key).",
                "error_type": "not_configured",
            })
            continue

        if first_attempted is None:
            first_attempted = provider_key

        try:
            result = await service.generate(system_prompt, user_prompt, max_tokens=max_tokens)
            _log_ai_call(db, provider_key, operation, True, result["response_time_ms"], "",
                         fallback_used=(provider_key != first_attempted))
            return {
                "text": result["text"],
                "provider": provider_key,
                "provider_label": PROVIDER_LABELS[provider_key],
                "fallback_used": provider_key != first_attempted,
                "original_provider": first_attempted,
                "original_provider_label": PROVIDER_LABELS.get(first_attempted, first_attempted),
                "attempts": attempts,
            }
        except AIProviderError as e:
            _log_ai_call(db, provider_key, operation, False, 0, e.error_type)
            attempts.append({
                "provider": provider_key,
                "success": False,
                "message": e.message,
                "error_type": e.error_type,
            })
            continue

    raise AllProvidersUnavailableError(attempts)


def _log_ai_call(db, provider, operation, success, response_time_ms, error_type, fallback_used=False):
    try:
        log = AILog(
            timestamp=datetime.now(timezone.utc),
            provider=provider,
            operation=operation,
            success=success,
            response_time_ms=response_time_ms,
            error_type=error_type or "",
            fallback_used=fallback_used,
        )
        db.add(log)
        db.commit()
    except Exception:
        db.rollback()


async def test_provider(provider_key: str) -> dict:
    """Used by the AI Operations Center 'Test' buttons."""
    if provider_key not in PROVIDERS:
        return {"provider": provider_key, "success": False, "message": "Unknown provider.", "response_time_ms": 0}

    service = PROVIDERS[provider_key]
    if not service.is_configured():
        return {
            "provider": provider_key,
            "provider_label": PROVIDER_LABELS[provider_key],
            "success": False,
            "message": f"{PROVIDER_LABELS[provider_key]} is not configured (no API key set).",
            "response_time_ms": 0,
            "status": "not_configured",
        }

    try:
        result = await service.generate(
            "You are a connectivity test.",
            "Reply with exactly one short sentence confirming you are online.",
            max_tokens=40,
        )
        return {
            "provider": provider_key,
            "provider_label": PROVIDER_LABELS[provider_key],
            "success": True,
            "message": result["text"],
            "response_time_ms": result["response_time_ms"],
            "status": "available",
        }
    except AIProviderError as e:
        return {
            "provider": provider_key,
            "provider_label": PROVIDER_LABELS[provider_key],
            "success": False,
            "message": e.message,
            "response_time_ms": 0,
            "status": "error",
            "error_type": e.error_type,
        }


def extract_json(text: str) -> Optional[dict]:
    """Best-effort extraction of a JSON object from an AI response that may
    include markdown code fences or explanatory text around the JSON."""
    if not text:
        return None
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidate = fence_match.group(1) if fence_match else None
    if not candidate:
        brace_match = re.search(r"(\{.*\})", text, re.DOTALL)
        candidate = brace_match.group(1) if brace_match else None
    if not candidate:
        return None
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None
