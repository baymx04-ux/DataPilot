"""Sandbox output validation.

Validates the output dict produced by the sandbox runner
(backend/app/services/sandbox/runner.py) against a strict Pydantic schema.
Rejects invalid JSON, unexpected fields, oversized strings/arrays,
malformed result structures, unsupported chart types and invalid chart data.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.config import settings
from app.services.sandbox.exceptions import SandboxOutputError

MAX_CHART_POINTS = 1000
MAX_CHART_CATEGORIES = 50
ALLOWED_CHART_TYPES = {"bar", "line", "scatter", "pie"}


class ChartSpec(BaseModel):
    """Validated chart specification returned from a sandbox run."""

    model_config = ConfigDict(extra="forbid")

    chart_type: Literal["bar", "line", "scatter", "pie"] = "bar"
    title: str | None = None
    x_column: str | None = None
    y_column: str | None = None
    data: list[dict[str, Any]] | None = None

    @field_validator("data")
    @classmethod
    def _bound_data_points(cls, v: list[dict[str, Any]] | None) -> list[dict[str, Any]] | None:
        """Bound chart data points to prevent unbounded responses."""
        if v is None:
            return None
        return v[:MAX_CHART_POINTS]

    @field_validator("title", "x_column", "y_column", mode="before")
    @classmethod
    def _truncate_strings(cls, v: str | None) -> str | None:
        """Bound chart string fields."""
        if v is None:
            return None
        return str(v)[:MAX_CHART_CATEGORIES]


class SandboxOutput(BaseModel):
    """Strictly validated output from a sandbox code execution run.

    Fields mirror the contract written by backend/app/services/sandbox/runner.py.
    Extra fields are rejected to prevent model output from smuggling
    unexpected keys into the application.
    """

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "error", "timeout", "blocked"]
    stdout: str
    stderr: str
    exit_code: int
    duration_ms: int
    result: Any
    chart_spec: ChartSpec | None = None
    truncated: bool

    @field_validator("stdout", "stderr")
    @classmethod
    def _bound_output(cls, v: str) -> str:
        """Bound stdout/stderr to the configured output limit."""
        limit = settings.SANDBOX_OUTPUT_LIMIT_BYTES
        if len(v) > limit:
            return v[:limit] + f"\n...[truncated, {len(v) - limit} more chars]"
        return v

    @field_validator("result")
    @classmethod
    def _validate_result(cls, v: Any) -> Any:
        """Ensure result is JSON-compatible and bounded in size."""
        import json

        if v is None:
            return None
        # JSON-compatible scalar types pass through unchanged
        if isinstance(v, (str, int, float, bool)) or v is None:
            return v
        # Recursively validate collections
        if isinstance(v, list):
            return [cls._validate_result(item) for item in v]
        if isinstance(v, dict):
            return {str(k): cls._validate_result(item) for k, item in v.items()}
        # Fall back to string representation for anything else
        return str(v)

    @model_validator(mode="after")
    def _bound_result_size(self) -> "SandboxOutput":
        """Bound the serialized result size."""
        import json

        if self.result is not None:
            result_text = json.dumps(self.result, default=str)
            limit = 50_000
            if len(result_text) > limit:
                result_text = result_text[:limit]
                try:
                    self.result = json.loads(result_text)
                except (json.JSONDecodeError, ValueError):
                    self.result = result_text
                self.truncated = True
        return self


def validate_sandbox_output(raw: dict[str, Any]) -> SandboxOutput:
    """Validate raw sandbox output against the strict schema.

    Args:
        raw: The raw output dict read from the sandbox runner's
            result.json file.

    Returns:
        A validated SandboxOutput model instance.

    Raises:
        SandboxOutputError: If the output fails validation (invalid JSON,
            unexpected fields, oversized content, malformed result/chart).
    """
    try:
        return SandboxOutput.model_validate(raw)
    except Exception as exc:  # pydantic.ValidationError or ValueError
        raise SandboxOutputError(
            f"Sandbox output validation failed: {exc}"
        ) from exc

