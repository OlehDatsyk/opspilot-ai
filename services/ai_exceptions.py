"""Shared exception types used by every AI provider service.

The AI router relies on these specific types to decide whether a
failure is worth falling back from and to build a clear, non-technical
message for the frontend.
"""


class AIProviderError(Exception):
    """Base class for all AI provider errors."""
    error_type = "provider_error"

    def __init__(self, message: str, provider: str = ""):
        super().__init__(message)
        self.message = message
        self.provider = provider


class NotConfiguredError(AIProviderError):
    error_type = "not_configured"


class AuthenticationError(AIProviderError):
    error_type = "authentication_error"


class RateLimitError(AIProviderError):
    error_type = "rate_limit"


class QuotaExceededError(AIProviderError):
    error_type = "quota_exceeded"


class TimeoutErrorAI(AIProviderError):
    error_type = "timeout"


class NetworkErrorAI(AIProviderError):
    error_type = "network_error"


class InvalidResponseError(AIProviderError):
    error_type = "invalid_response"


class APIError(AIProviderError):
    error_type = "api_error"
