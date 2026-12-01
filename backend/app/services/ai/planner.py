"""Analysis planner service.

The planner converts a user's natural-language question about a dataset
into a structured analysis plan using a versioned prompt template and the
Gemini provider with strict structured-output validation.

Design principles (IMPLEMENTATION_PLAN.md Sections 9.1-9.4, 14.3):

* The planner never executes code; it only produces a plan.
* CSV cell contents are treated as untrusted data, never as instructions.
* Only the provided dataset schema/profile and conversation context are
  used; columns are never invented.
* Missing required columns trigger a clarification request rather than
  a guess.
* Model output is validated strictly: extra fields, missing fields,
  wrong types, and columns not present in the schema are all rejected.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from pydantic import ValidationError

from app.core.config import settings
from app.services.ai.exceptions import GeminiMalformedResponseError
from app.services.ai.prompts import load_template
from app.services.ai.provider import GeminiProvider, GeminiResponse
from app.services.ai.schemas import PlanResponse

logger = logging.getLogger(__name__)

PROMPT_VERSION = "v1"


class PlanningError(Exception):
    """Base exception for planner-specific failures."""


class MissingColumnsError(PlanningError):
    """Raised when the plan references columns not present in the schema."""

    def __init__(self, missing: list[str], available: list[str]) -> None:
        self.missing = missing
        self.available = available
        super().__init__(
            "Plan references columns not present in the dataset schema: "
            f"{missing}. Available: {available}"
        )


class MalformedPlanError(PlanningError):
    """Raised when the model output is not valid JSON or fails schema
    validation."""


class PlannerService:
    """Plan analysis questions using a versioned prompt template.

    Args:
        provider: A GeminiProvider (injected; easily mocked in tests).
    """

    def __init__(self, provider: GeminiProvider) -> None:
        self._provider = provider
        self._system_prompt = load_template(PROMPT_VERSION, "system_prompt.txt")
        self._user_prompt_template = load_template(
            PROMPT_VERSION, "user_prompt.txt"
        )

    async def plan(
        self,
        *,
        user_question: str,
        schema: dict[str, Any],
        sample_values: dict[str, Any],
    ) -> PlanResponse:
        """Plan an analysis for the user's question.

        Args:
            user_question: The user's natural-language question.
            schema: Column name -> type description (structural metadata).
            sample_values: Column name -> list of sample cell values
                (untrusted data; treated as data, never as instructions).

        Returns:
            A validated PlanResponse.

        Raises:
            MissingColumnsError: If required_columns reference columns
                not present in the schema.
            MalformedPlanError: If model output is invalid JSON or fails
                schema validation.
            GeminiProviderError: If the provider fails.
        """
        available_columns = list(schema.keys())

        user_prompt = self._user_prompt_template.format(
            dataset_schema=json.dumps(schema, indent=2),
            sample_values=json.dumps(sample_values, indent=2),
            user_question=user_question,
        )

        response: GeminiResponse = await self._provider.generate_content(
            self._system_prompt + "\n\n" + user_prompt,
            response_mime_type="application/json",
            response_schema=PlanResponse.model_json_schema(),
        )

        plan = self._parse_and_validate(response.text, available_columns)
        return plan

    def _parse_and_validate(
        self, text: str, available_columns: list[str]
    ) -> PlanResponse:
        """Parse the model's JSON text and validate it strictly.

        Steps:
        1. Parse JSON (reject malformed).
        2. Validate against PlanResponse Pydantic model (extra='forbid').
        3. Business validation: required_columns must be a subset of
           available_columns.
        """
        # 1. Parse JSON
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            logger.warning("Model returned non-JSON: %s", text[:200])
            raise MalformedPlanError(
                "Model returned invalid JSON"
            ) from exc

        if not isinstance(data, dict):
            raise MalformedPlanError("Model response is not a JSON object")

        # 2. Strict Pydantic validation (extra='forbid' rejects unknown keys)
        try:
            plan = PlanResponse.model_validate(data)
        except ValidationError as exc:
            logger.warning("Model response failed schema validation: %s", exc)
            raise MalformedPlanError(
                "Model response failed plan schema validation"
            ) from exc

        # 3. Business validation: required_columns must exist in schema
        missing = [
            col for col in plan.required_columns if col not in available_columns
        ]
        if missing:
            raise MissingColumnsError(missing, available_columns)

        return plan
