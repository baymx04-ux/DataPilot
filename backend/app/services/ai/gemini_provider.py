"""Concrete Gemini provider backed by the google-genai SDK."""

from __future__ import annotations

import logging
from typing import Any, Type

from google import genai
from google.genai.errors import APIError
from pydantic import BaseModel
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import settings
from app.services.ai.exceptions import (
    GeminiMalformedResponseError,
    GeminiProviderError,
    GeminiProviderFailureError,
    GeminiQuotaError,
    GeminiTimeoutError,
)
from app.services.ai.provider import GeminiProvider, GeminiResponse

logger = logging.getLogger(__name__)

# HTTP status codes that are safe to retry (transient failures).
_RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}

# Status codes mapped to specific exception types.
_QUOTA_STATUS_CODES = {429}
_TIMEOUT_STATUS_CODES = {408, 504}


def _map_error(exc: APIError) -> GeminiProviderError:
    """Map a google-genai APIError to a typed GeminiProviderError.

    Never includes the response body (which may contain prompts or secrets)
    in the raised exception message.
    """
    status = getattr(exc, "code", None)
    if status in _QUOTA_STATUS_CODES:
        return GeminiQuotaError("Gemini quota exhausted or rate limited", status_code=status)
    if status in _TIMEOUT_STATUS_CODES:
        return GeminiTimeoutError("Gemini request timed out", status_code=status)
    if status in _RETRYABLE_STATUS_CODES:
        return GeminiProviderFailureError("Gemini provider failure", status_code=status)
    return GeminiProviderFailureError("Gemini provider error", status_code=status)


def _sanitize_response_schema(schema: Any) -> Any:
    """Strip JSON Schema keywords rejected by the Gemini API (e.g. additionalProperties)."""
    if isinstance(schema, dict):
        return {
            k: _sanitize_response_schema(v)
            for k, v in schema.items()
            if k != "additionalProperties"
        }
    if isinstance(schema, list):
        return [_sanitize_response_schema(item) for item in schema]
    return schema


class GoogleGenaiProvider(GeminiProvider):
    """Gemini provider implemented with the official google-genai SDK.

    Reads configuration from pydantic-settings. The API key is passed only to
    the SDK client and is never logged.
    """

    def __init__(self, client: Any | None = None) -> None:
        if client is not None:
            self._client = client
        else:
            if not settings.GEMINI_API_KEY:
                raise GeminiProviderError(
                    "GEMINI_API_KEY is not configured", status_code=None
                )
            self._client = genai.Client(
                api_key=settings.GEMINI_API_KEY,
                http_options=genai.types.HttpOptions(
                    timeout=settings.GEMINI_TIMEOUT_SECONDS * 1000
                ),
            )
        self._model = settings.GEMINI_MODEL or "gemini-3.5-flash-lite"

    async def generate_content(
        self,
        prompt: str,
        *,
        response_schema: Type[BaseModel] | dict[str, Any] | None = None,
        response_mime_type: str | None = None,
    ) -> GeminiResponse:
        """Generate content from a prompt.

        See GeminiProvider.generate_content for argument details.
        """
        config: dict[str, Any] = {}
        if response_mime_type is not None:
            config["response_mime_type"] = response_mime_type
        if response_schema is not None:
            config["response_schema"] = _sanitize_response_schema(response_schema)

        return await self._generate_with_retry(
            prompt, config if config else None
        )

    @retry(
        stop=stop_after_attempt(settings.GEMINI_MAX_RETRIES + 1),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(
            (GeminiTimeoutError, GeminiProviderFailureError)
        ),
        reraise=True,
    )
    async def _generate_with_retry(
        self, prompt: str, config: dict[str, Any] | None
    ) -> GeminiResponse:
        try:
            response = await self._client.aio.models.generate_content(
                model=self._model,
                contents=prompt,
                config=config,
            )
        except APIError as exc:
            raise _map_error(exc) from exc
        except Exception as exc:  # network, DNS, etc.
            logger.exception("Gemini provider request failed")
            detail = str(exc).strip() or type(exc).__name__
            raise GeminiProviderFailureError(detail) from exc

        text = response.text or ""
        if not text.strip():
            raise GeminiMalformedResponseError("Empty response from Gemini")
        return GeminiResponse(text=text, raw=response)
