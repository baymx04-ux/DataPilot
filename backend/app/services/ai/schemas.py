"""Strict Pydantic schemas for the AI planning response.

These schemas validate structured output from Gemini during the PLANNING
stage of the agent pipeline. Extra fields are rejected (extra='forbid')
and cross-field consistency rules enforce the clarification contract.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Literal, Self


class PlanResponse(BaseModel):
    """Structured analysis plan produced by the planning stage.

    Fields mirror the example planning response in IMPLEMENTATION_PLAN.md
    Section 9.2. Extra fields are rejected to prevent prompt-injection
    or model drift from introducing unexpected keys.
    """

    model_config = {"extra": "forbid"}

    intent: Literal[
        "aggregate",
        "filter",
        "sort_top_n",
        "group_by",
        "descriptive_statistics",
        "missing_value_analysis",
        "duplicate_detection",
        "visualization_request",
    ]
    understood_question: str = Field(min_length=1)
    assumptions: list[str] = Field(default_factory=list)
    required_columns: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    needs_clarification: bool = False
    clarifying_question: str | None = None

    @field_validator("understood_question")
    @classmethod
    def _understood_question_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("understood_question must not be empty")
        return v.strip()

    @field_validator("assumptions", "required_columns", "steps", mode="before")
    @classmethod
    def _coerce_none_to_list(cls, v):
        """Treat null as an empty list for list fields."""
        if v is None:
            return []
        return v

    @field_validator("clarifying_question", mode="before")
    @classmethod
    def _coerce_empty_str_to_none(cls, v):
        """Treat empty string as null for clarifying_question."""
        if v == "":
            return None
        return v

    @model_validator(mode="after")
    def _clarification_consistency(self) -> Self:
        """Enforce the clarification contract between needs_clarification,
        clarifying_question, and steps."""
        if self.needs_clarification:
            if not self.clarifying_question or not self.clarifying_question.strip():
                raise ValueError(
                    "clarifying_question is required when needs_clarification is true"
                )
        else:
            if self.clarifying_question is not None:
                raise ValueError(
                    "clarifying_question must be null when needs_clarification is false"
                )
            if not self.steps:
                raise ValueError(
                    "steps must be non-empty when needs_clarification is false"
                )
        return self

    @field_validator("steps")
    @classmethod
    def _steps_not_empty_strings(cls, v: list[str]) -> list[str]:
        """Reject empty or whitespace-only step strings."""
        cleaned = [s.strip() for s in v if s and s.strip()]
        if len(cleaned) != len(v):
            raise ValueError("steps must not contain empty or whitespace-only strings")
        return cleaned

    @field_validator("required_columns")
    @classmethod
    def _required_columns_not_empty_strings(cls, v: list[str]) -> list[str]:
        """Reject empty or whitespace-only column names."""
        cleaned = [c.strip() for c in v if c and c.strip()]
        if len(cleaned) != len(v):
            raise ValueError(
                "required_columns must not contain empty or whitespace-only strings"
            )
        return cleaned
