"""Request/response schemas for the orchestration layer."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.services.sandbox.output import ChartSpec


class AnalysisRunRequest(BaseModel):
    """Request to start a new analysis run."""

    conversation_id: str
    question: str


class TableData(BaseModel):
    """Bounded, display-ready table derived from the sandbox ``result``.

    Cells are stringified only for rendering. Values are never invented:
    the table is a direct projection of the actual execution result.
    """

    columns: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    truncated: bool = False


class MethodDetails(BaseModel):
    """How the analysis was performed, derived from the approved plan."""

    intent: str
    understood_question: str
    assumptions: list[str] = Field(default_factory=list)
    required_columns: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class VerificationDetails(BaseModel):
    """Independent verification evidence for an analysis result."""

    metric_name: str
    primary_value: Any = None
    independent_value: Any = None
    comparison_status: str
    explanation: str | None = None


class AnalysisRunResponse(BaseModel):
    """Response from the orchestrator after running an analysis."""

    run_id: str
    status: str  # completed, needs_clarification, failed, blocked
    answer: str | None = None
    verification_status: str | None = None
    error_message: str | None = None
    attempt_count: int = 0
    conversation_id: str
    # Structured result data for the analysis workspace. All fields are
    # derived from actual execution output / verification evidence.
    table: TableData | None = None
    chart_spec: ChartSpec | None = None
    method_details: MethodDetails | None = None
    verification: VerificationDetails | None = None


class PlanSummary(BaseModel):
    """Summarized view of the planner's output for inclusion in responses."""

    intent: str
    understood_question: str
    assumptions: list[str]
    required_columns: list[str]
    steps: list[str]
    needs_clarification: bool


class CodeSummary(BaseModel):
    """Summarized view of the generated code for inclusion in responses."""

    explanation: str
    code: str
    result_description: str
    chart_requested: bool
    verification_requested: bool
