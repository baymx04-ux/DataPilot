"""Exceptions raised by the Gemini provider layer and the code-generation
layer."""

from __future__ import annotations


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


# ---------------------------------------------------------------------------
# Code generation exceptions
# ---------------------------------------------------------------------------


class CodeGenerationError(Exception):
    """Base exception for code generation and policy validation failures."""


class MalformedCodeError(CodeGenerationError):
    """Raised when the model output is not valid JSON or fails code
    response schema validation."""


class OversizedCodeError(CodeGenerationError):
    """Raised when the generated code exceeds the size limit."""


class PolicyViolationError(CodeGenerationError):
    """Raised when generated code violates the sandbox code contract.

    Attributes:
        construct: A description of the offending construct.
        line: The source line number where the construct was found, if
            available.
    """

    def __init__(
        self, message: str, construct: str | None = None, line: int | None = None
    ) -> None:
        super().__init__(message)
        self.construct = construct
        self.line = line
