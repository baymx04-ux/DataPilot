"""Request/response schemas for the orchestration layer."""

from __future__ import annotations

from pydantic import BaseModel


class AnalysisRunRequest(BaseModel):
    """Request to start a new analysis run."""

    conversation_id: str
    question: str


class AnalysisRunResponse(BaseModel):
    """Response from the orchestrator after running an analysis."""

    run_id: str
    status: str  # completed, needs_clarification, failed, blocked
    answer: str | None = None
    verification_status: str | None = None
    error_message: str | None = None
    attempt_count: int = 0
    conversation_id: str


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
