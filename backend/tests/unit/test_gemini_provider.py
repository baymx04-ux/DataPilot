"""Unit tests for the Gemini provider client.

These tests use a mock genai.Client so no real API key is required and no
quota is consumed. They exercise the provider interface and the concrete
google-genai implementation.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from google.genai.errors import APIError

from app.core.config import settings
from app.services.ai.exceptions import (
    GeminiMalformedResponseError,
    GeminiProviderError,
    GeminiProviderFailureError,
    GeminiQuotaError,
    GeminiTimeoutError,
)
from app.services.ai.gemini_provider import GoogleGenaiProvider


def _make_client(response_text: str | None = None, exc: Exception | None = None):
    """Build a mock genai.Client whose aio.models.generate_content is controllable."""
    client = MagicMock()
    response = MagicMock()
    response.text = response_text
    mock_gen = AsyncMock()
    if exc is not None:
        mock_gen.side_effect = exc
    else:
        mock_gen.return_value = response
    client.aio.models.generate_content = mock_gen
    return client


def _run(coro):
    import asyncio

    return asyncio.run(coro)


def test_valid_text_response():
    """A valid model response is returned as text."""
    client = _make_client(response_text="The answer is 42")
    provider = GoogleGenaiProvider(client=client)
    result = _run(provider.generate_content("What is the answer?"))
    assert result.text == "The answer is 42"
    assert result.raw is not None


def test_structured_output_config_is_passed():
    """response_mime_type and response_schema are forwarded to the SDK."""
    client = _make_client(response_text='{"intent": "aggregate"}')
    provider = GoogleGenaiProvider(client=client)
    _run(
        provider.generate_content(
            "plan this",
            response_mime_type="application/json",
            response_schema={"type": "object"},
        )
    )
    call_kwargs = client.aio.models.generate_content.call_args.kwargs
    assert call_kwargs["config"]["response_mime_type"] == "application/json"
    assert call_kwargs["config"]["response_schema"] == {"type": "object"}


def test_empty_response_raises_malformed():
    """An empty response raises GeminiMalformedResponseError."""
    client = _make_client(response_text="")
    provider = GoogleGenaiProvider(client=client)
    with pytest.raises(GeminiMalformedResponseError):
        _run(provider.generate_content("say something"))


def test_quota_error_raises_gemini_quota_error():
    """HTTP 429 maps to GeminiQuotaError."""
    client = _make_client(exc=APIError(code=429, response_json={}, response=None))
    provider = GoogleGenaiProvider(client=client)
    with pytest.raises(GeminiQuotaError):
        _run(provider.generate_content("x"))


def test_timeout_error_raises_gemini_timeout_error():
    """HTTP 504 maps to GeminiTimeoutError."""
    client = _make_client(exc=APIError(code=504, response_json={}, response=None))
    provider = GoogleGenaiProvider(client=client)
    with pytest.raises(GeminiTimeoutError):
        _run(provider.generate_content("x"))


def test_provider_failure_raises_gemini_provider_failure_error():
    """HTTP 500 maps to GeminiProviderFailureError."""
    client = _make_client(exc=APIError(code=500, response_json={}, response=None))
    provider = GoogleGenaiProvider(client=client)
    with pytest.raises(GeminiProviderFailureError):
        _run(provider.generate_content("x"))


def test_no_api_key_raises_without_client(monkeypatch):
    """Constructing without an API key or injected client raises."""
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    with pytest.raises(GeminiProviderError):
        GoogleGenaiProvider()


def test_transient_failure_is_retried():
    """A 500 is retried once and succeeds on the second attempt."""
    client = MagicMock()
    response = MagicMock()
    response.text = "ok after retry"
    call_count = {"n": 0}

    async def flaky(*args, **kwargs):
        call_count["n"] += 1
        if call_count["n"] == 1:
            raise APIError(code=500, response_json={}, response=None)
        return response

    client.aio.models.generate_content = flaky
    provider = GoogleGenaiProvider(client=client)
    result = _run(provider.generate_content("x"))
    assert result.text == "ok after retry"
    assert call_count["n"] == 2


def test_interface_is_abstract():
    """GeminiProvider cannot be instantiated directly."""
    from app.services.ai.provider import GeminiProvider

    with pytest.raises(TypeError):
        GeminiProvider()
