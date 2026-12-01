"""Exceptions raised by the Gemini provider layer."""


class GeminiProviderError(Exception):
    """Base exception for Gemini provider errors."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GeminiQuotaError(GeminiProviderError):
    """Quota exhausted or rate limited (typically HTTP 429)."""


class GeminiTimeoutError(GeminiProviderError):
    """Request timed out (typically HTTP 408/504 or client timeout)."""


class GeminiProviderFailureError(GeminiProviderError):
    """Generic provider failure (other 4xx/5xx or unknown)."""


class GeminiMalformedResponseError(GeminiProviderError):
    """Model returned invalid or unexpected output."""
