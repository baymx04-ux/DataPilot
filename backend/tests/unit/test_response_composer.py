"""Unit tests for the ResponseComposer service.

These tests verify that response composition is grounded only in actual
execution output and verification evidence — never inventing metrics,
rows, totals, chart values, or verification success.
"""

from __future__ import annotations

from typing import Any

import pytest

from app.services.ai.schemas import PlanResponse
from app.services.orchestrator.response_composer import ResponseComposer
from app.services.sandbox.output import ChartSpec, SandboxOutput
from app.services.verification.service import VerificationResult


def _make_plan(**overrides: Any) -> PlanResponse:
    data: dict[str, Any] = {
        "intent": "aggregate",
        "understood_question": "What is the total sales amount?",
        "assumptions": ["The amount column contains numeric values"],
        "required_columns": ["amount"],
        "steps": ["Read the amount column", "Sum all values", "Return the total"],
        "needs_clarification": False,
        "clarifying_question": None,
    }
    data.update(overrides)
    return PlanResponse(**data)


def _make_sandbox_output(**overrides: Any) -> SandboxOutput:
    data: dict[str, Any] = {
        "status": "ok",
        "stdout": "",
        "stderr": "",
        "exit_code": 0,
        "duration_ms": 100,
        "result": 42,
        "chart_spec": None,
        "truncated": False,
    }
    data.update(overrides)
    return SandboxOutput(**data)


def _make_chart_spec(**overrides: Any) -> ChartSpec:
    data: dict[str, Any] = {
        "chart_type": "bar",
        "title": "Sales by Region",
        "x_column": "region",
        "y_column": "amount",
        "data": [{"region": "North", "amount": 100}, {"region": "South", "amount": 200}],
    }
    data.update(overrides)
    return ChartSpec(**data)


def _make_verification_result(**overrides: Any) -> VerificationResult:
    data: dict[str, Any] = {
        "metric_name": "sum_amount",
        "primary_method": "sandbox",
        "independent_method": "duckdb",
        "primary_value_json": 42,
        "independent_value_json": 42,
        "comparison_status": "verified",
        "tolerance_json": {"relative": 1e-9, "absolute": 1e-9},
        "explanation": "Independent DuckDB sum of amount matched primary value.",
    }
    data.update(overrides)
    return VerificationResult(**data)


class TestResponseComposerDirectAnswer:
    """The response must answer the question directly using actual values."""

    def test_answers_question_with_actual_result(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=150)

        answer = composer.compose(
            question="What is the total sales?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
        )

        assert "total sales" in answer.lower()
        assert "150" in answer
        assert "The result is: 150" in answer

    def test_uses_question_verbatim(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=7)

        answer = composer.compose(
            question="How many rows are in the dataset?",
            schema={"id": "integer"},
            plan=plan,
            sandbox_output=output,
        )

        assert "How many rows are in the dataset?" in answer

    def test_no_result_returns_honest_message(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=None)

        answer = composer.compose(
            question="What is the average?",
            schema={"score": "float"},
            plan=plan,
            sandbox_output=output,
        )

        assert "No numeric result was returned" in answer


class TestResponseComposerVerification:
    """Verification status must be clearly stated, never invented."""

    def test_verified_status(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=100)
        verification = _make_verification_result(comparison_status="verified")

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
            verification_result=verification,
        )

        assert "verified" in answer.lower()
        assert "matched the sandbox result" in answer
        assert "DuckDB" in answer

    def test_mismatch_status_disclosed(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=100)
        verification = _make_verification_result(
            comparison_status="mismatch",
            primary_value_json=100,
            independent_value_json=95,
        )

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
            verification_result=verification,
        )

        assert "mismatch" in answer.lower()
        assert "not be treated as verified" in answer
        assert "100" in answer
        assert "95" in answer

    def test_not_applicable_status(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=5)
        verification = _make_verification_result(
            comparison_status="not_applicable",
        )

        answer = composer.compose(
            question="What is the count?",
            schema={"id": "integer"},
            plan=plan,
            sandbox_output=output,
            verification_result=verification,
        )

        assert "not applicable" in answer.lower()

    def test_verification_error_status(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=10)
        verification = _make_verification_result(
            comparison_status="verification_error",
            explanation="Dataset file not found",
        )

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
            verification_result=verification,
        )

        assert "error" in answer.lower()
        assert "Dataset file not found" in answer

    def test_unverified_status(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=10)
        verification = _make_verification_result(
            comparison_status="unverified",
        )

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
            verification_result=verification,
        )

        assert "unverified" in answer.lower()

    def test_no_verification_requested(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=10)

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
            verification_result=None,
        )

        assert "not requested" in answer.lower()


class TestResponseComposerChartReference:
    """Charts must only be referenced when backed by actual output."""

    def test_chart_included_when_spec_present(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan(intent="visualization_request")
        output = _make_sandbox_output(
            result=None,
            chart_spec=_make_chart_spec(),
        )

        answer = composer.compose(
            question="Show me a chart of sales by region",
            schema={"region": "text", "amount": "integer"},
            plan=plan,
            sandbox_output=output,
        )

        assert "bar chart" in answer.lower()
        assert "Sales by Region" in answer
        assert "region" in answer
        assert "amount" in answer
        assert "2" in answer  # data points count

    def test_no_chart_when_spec_absent(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=42, chart_spec=None)

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
        )

        assert "chart" not in answer.lower()


class TestResponseComposerAssumptionsAndLimitations:
    """Assumptions and limitations must come from actual plan/evidence."""

    def test_assumptions_from_plan(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan(
            assumptions=[
                "The amount column contains only positive values",
                "No missing values in the amount column",
            ]
        )
        output = _make_sandbox_output(result=100)

        answer = composer.compose(
            question="What is the total?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
        )

        assert "Assumptions and limitations" in answer
        assert "amount column contains only positive values" in answer
        assert "No missing values in the amount column" in answer

    def test_limitation_not_applicable_verification(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=5)
        verification = _make_verification_result(
            comparison_status="not_applicable",
        )

        answer = composer.compose(
            question="What is the count?",
            schema={"id": "integer"},
            plan=plan,
            sandbox_output=output,
            verification_result=verification,
        )

        assert "Limitation" in answer
        assert "not available" in answer.lower()

    def test_limitation_mismatch_verification(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=100)
        verification = _make_verification_result(
            comparison_status="mismatch",
            primary_value_json=100,
            independent_value_json=99,
        )

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
            verification_result=verification,
        )

        assert "unconfirmed" in answer.lower()

    def test_truncation_notice(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=[1, 2, 3], truncated=True)

        answer = composer.compose(
            question="List the values",
            schema={"value": "integer"},
            plan=plan,
            sandbox_output=output,
        )

        assert "truncated" in answer.lower()

    def test_no_assumptions_no_limitations_section(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan(assumptions=[], required_columns=[])
        output = _make_sandbox_output(result=10)
        verification = _make_verification_result(
            comparison_status="verified",
        )

        answer = composer.compose(
            question="What is the value?",
            schema={"x": "integer"},
            plan=plan,
            sandbox_output=output,
            verification_result=verification,
        )

        # No limitations section should appear (verified, no truncation,
        # no assumptions, required_columns empty means no scope limitation)
        assert "Assumptions and limitations" not in answer


class TestResponseComposerFailure:
    """Execution failures must be reported honestly."""

    def test_timeout_status(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(status="timeout", stderr="timed out")

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
        )

        assert "unable to complete" in answer.lower()
        assert "time limit" in answer.lower()

    def test_blocked_status(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(status="blocked", stderr="policy violation")

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
        )

        assert "blocked" in answer.lower()

    def test_error_status_with_stderr(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(
            status="error", stderr="ZeroDivisionError: division by zero"
        )

        answer = composer.compose(
            question="What is the average?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
        )

        assert "error" in answer.lower()
        assert "ZeroDivisionError" in answer

    def test_execution_error_parameter(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(status="ok", result=10)

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
            execution_error="Sandbox crashed unexpectedly",
        )

        assert "unable to complete" in answer.lower()
        assert "Sandbox crashed unexpectedly" in answer

    def test_no_sandbox_output(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()

        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=None,
        )

        assert "unable to complete" in answer.lower()
        assert "No result was produced" in answer


class TestResponseComposerNeverInvents:
    """The composer must never invent values absent from supplied input."""

    def test_does_not_invent_metric_name(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan(required_columns=["revenue"])
        output = _make_sandbox_output(result=500)

        answer = composer.compose(
            question="What is the total revenue?",
            schema={"revenue": "integer"},
            plan=plan,
            sandbox_output=output,
        )

        # Only mentions columns from the plan/schema
        assert "revenue" in answer
        # Does not mention any column not in the plan
        assert "profit" not in answer
        assert "cost" not in answer

    def test_does_not_invent_verification_success(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=100)
        # No verification result passed at all
        answer = composer.compose(
            question="What is the sum?",
            schema={"amount": "integer"},
            plan=plan,
            sandbox_output=output,
            verification_result=None,
        )

        assert "verified" not in answer.lower()
        assert "not requested" in answer.lower()

    def test_float_result_formatted(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=25.5)

        answer = composer.compose(
            question="What is the average?",
            schema={"score": "float"},
            plan=plan,
            sandbox_output=output,
        )

        assert "25.5" in answer

    def test_list_result_formatted(self) -> None:
        composer = ResponseComposer()
        plan = _make_plan()
        output = _make_sandbox_output(result=["a", "b", "c"])

        answer = composer.compose(
            question="List the categories",
            schema={"category": "text"},
            plan=plan,
            sandbox_output=output,
        )

        assert "3 item(s)" in answer
        assert "a" in answer
        assert "b" in answer
        assert "c" in answer
