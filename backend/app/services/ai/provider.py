"""Abstract interface and response type for the Gemini provider.

The interface is intentionally small and side-effect free so it can be mocked
in unit tests without consuming quota or requiring an API key.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Type

from pydantic import BaseModel


@dataclass
class GeminiResponse:
    """Result from a Gemini generate_content call."""

    text: str
    raw: Any


class GeminiProvider(ABC):
    """Abstract interface for generating content with Gemini.

    Concrete implementations may call the real Google GenAI SDK or a test
    double.
    """

    @abstractmethod
    async def generate_content(
        self,
        prompt: str,
        *,
        response_schema: Type[BaseModel] | dict[str, Any] | None = None,
        response_mime_type: str | None = None,
    ) -> GeminiResponse:
        """Generate content from a prompt.

        Args:
            prompt: The user/system prompt to send to the model.
            response_schema: Optional Pydantic model or JSON schema for
                structured JSON output.
            response_mime_type: Optional MIME type for the response
                (e.g. "application/json").

        Returns:
            A GeminiResponse with the model's text output.

        Raises:
            GeminiQuotaError: if quota is exhausted or rate limited.
            GeminiTimeoutError: if the request times out.
            GeminiProviderFailureError: for other provider failures.
            GeminiMalformedResponseError: if the output is invalid.
        """
        raise NotImplementedError
