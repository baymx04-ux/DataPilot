"""Unit tests for the OrchestratorService.

These tests use mock dependencies so no real API key, database, or Docker
daemon is required. They exercise the full orchestration pipeline:

* Successful end-to-end flow (plan → generate → execute → observe →
  verify → respond → finish)
* Clarification request from planner (needs_clarification=True)
* PolicyViolationError (unsafe code - NOT retried, terminal)
* SandboxExecutionError (retryable attempt)
* SandboxTimeoutError (retryable attempt)
* Retry exhaustion (all MAX_AGENT_ATTEMPTS fail)
* GeminiProviderError (retryable)
* MalformedPlanError from planner
* MalformedCodeError from code generator
"""

import asyncio
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.database.models.conversation import Conversation
from app.database.models.dataset import Dataset
from app.database.models.message import Message
from app.database.models.user import User
from app.core.config import settings
from app.services.ai.code_generator import CodeGenerationService
from app.services.ai.exceptions import (
    MalformedCodeError,
    OversizedCodeError,
    PolicyViolationError,
)
from app.services.ai.planner import (
    MalformedPlanError,
    MissingColumnsError,
    PlannerService,
)
from app.services.ai.provider import GeminiProvider, GeminiResponse
from app.services.ai.exceptions import GeminiProviderError
from app.services.ai.schemas import CodeGenerationResponse, PlanResponse
from app.services.orchestrator.service import OrchestratorService
from app.services.orchestrator.schemas import AnalysisRunResponse
from app.services.sandbox.exceptions import (
    SandboxConfigurationError,
    SandboxError,
    SandboxExecutionError,
    SandboxTimeoutError,
)
from app.services.sandbox.manager import SandboxManager
from app.services.sandbox.output import ChartSpec, SandboxOutput
from app.services.verification.service import VerificationResult, VerificationService


def _make_user(user_id=None, email="user@example.com") -> User:
    return User(
        id=user_id or uuid.uuid4(),
        email=email,
        password_hash="hashed_password",
        is_active=True,
    )


def _make_dataset(user, storage_key=None) -> Dataset:
    return Dataset(
        id=uuid.uuid4(),
        user_id=user.id,
        name="test.csv",
        storage_key=storage_key or str(uuid.uuid4()) + ".csv",
        original_filename="test.csv",
        content_type="text/csv",
        file_size_bytes=100,
        row_count=10,
        column_count=3,
        status="uploaded",
        schema_json={
            "name": "text",
            "age": "integer",
            "city": "text",
            "revenue": "number",
        },
        profile_json={
            "name": {"type": "text", "null_count": 0},
            "age": {"type": "integer", "null_count": 0},
            "city": {"type": "text", "null_count": 0},
            "revenue": {"type": "number", "null_count": 0},
        },
    )


def _make_conversation(user, dataset) -> Conversation:
    return Conversation(
        id=uuid.uuid4(),
        user_id=user.id,
        dataset_id=dataset.id,
        title="Test conversation",
    )


def _make_plan(
    needs_clarification=False,
    clarifying_question=None,
) -> PlanResponse:
    return PlanResponse(
        intent="aggregate",
        understood_question="Test question analysis",
        assumptions=["revenue is summed per city"],
        required_columns=["city", "revenue"],
        steps=["Group by city", "Sum revenue"],
        needs_clarification=needs_clarification,
        clarifying_question=clarifying_question,
    )


def _make_code_response(
    code="result = df.groupby('city')['revenue'].sum().reset_index()",
    verification_requested=True,
) -> CodeGenerationResponse:
    return CodeGenerationResponse(
        explanation="Group revenue by city and sum it.",
        code=code,
        result_description="Aggregated revenue by city.",
        chart_request={
            "requested": False,
            "chart_type": "bar",
            "x_column": None,
            "y_column": None,
            "title": "",
        },
        verification_request={
            "requested": verification_requested,
            "metrics": ["revenue_by_city"] if verification_requested else [],
        },
    )


def _make_sandbox_output(
    status="ok",
    stdout="",
    stderr="",
    exit_code=0,
    duration_ms=42,
    result=None,
    chart_spec=None,
    truncated=False,
) -> SandboxOutput:
    return SandboxOutput(
        status=status,
        stdout=stdout,
        stderr=stderr,
        exit_code=exit_code,
        duration_ms=duration_ms,
        result=result,
        chart_spec=chart_spec,
        truncated=truncated,
    )


def _run(coro):
    """Run an async coroutine synchronously."""
    return asyncio.run(coro)


class TestOrchestratorSuccessfulFlow:
    """Happy path: plan → generate → execute → observe → verify → respond → finish."""

    def test_successful_analysis_flow(self):
        """Full pipeline completes successfully with verification."""
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.return_value = _make_plan()

        code_generator = AsyncMock(spec=CodeGenerationService)
        code_generator.generate = AsyncMock(return_value=_make_code_response())

        sandbox_manager = AsyncMock(spec=SandboxManager)
        sandbox_output = _make_sandbox_output(
            result={"city": "NYC", "revenue": 400.0},
        )
        sandbox_manager.run_analysis = AsyncMock(return_value=sandbox_output)

        verification_service = AsyncMock(spec=VerificationService)
        verification_service.verify.return_value = VerificationResult(
            metric_name="revenue_by_city",
            primary_method="sandbox",
            independent_method=None,
            primary_value_json={"city": "NYC", "revenue": 400.0},
            independent_value_json=None,
            comparison_status="verified",
            tolerance_json=None,
            explanation="Independent verification passed.",
        )

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        db = MagicMock()

        result = _run(
            orchestrator.run_analysis(
                db=db,
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="What is total revenue by city?",
            )
        )

        assert isinstance(result, AnalysisRunResponse)
        assert result.status == "completed"
        assert result.verification_status == "verified"
        assert result.answer is not None
        assert result.attempt_count == 1
        assert "Group revenue by city" in result.answer

        # Successful attempts persist execution evidence for the code API.
        added_logs = [
            call.args[0]
            for call in db.add.call_args_list
            if call.args and call.args[0].__class__.__name__ == "ExecutionLog"
        ]
        assert len(added_logs) == 1
        assert added_logs[0].execution_status == "success"
        assert added_logs[0].generated_code == _make_code_response().code

        # Verification evidence is persisted for the verification endpoint.
        added_rows = [
            call.args[0]
            for call in db.add.call_args_list
            if call.args and call.args[0].__class__.__name__ == "VerificationResult"
        ]
        assert len(added_rows) == 1
        assert str(added_rows[0].analysis_run_id) == result.run_id
        assert added_rows[0].metric_name == "revenue_by_city"
        assert added_rows[0].comparison_status == "verified"
        assert added_rows[0].primary_value_json == {
            "city": "NYC",
            "revenue": 400.0,
        }

        # Structured result view is projected from actual sandbox output.
        assert result.table is not None
        assert result.table.columns == ["city", "revenue"]
        assert result.table.rows == [["NYC", "400.0"]]
        assert result.table.truncated is False

        # No chart spec was produced, so none is passed through.
        assert result.chart_spec is None

        # Method details come from the approved plan.
        assert result.method_details is not None
        assert result.method_details.intent == "aggregate"
        assert result.method_details.understood_question == "Test question analysis"
        assert result.method_details.assumptions == ["revenue is summed per city"]
        assert result.method_details.required_columns == ["city", "revenue"]
        assert result.method_details.steps == ["Group by city", "Sum revenue"]
        # Verified results carry no limitation note.
        assert result.method_details.limitations == []

        # Verification evidence is surfaced, never upgraded.
        assert result.verification is not None
        assert result.verification.metric_name == "revenue_by_city"
        assert result.verification.primary_value == {"city": "NYC", "revenue": 400.0}
        assert result.verification.independent_value is None
        assert result.verification.comparison_status == "verified"
        assert (
            result.verification.explanation
            == "Independent verification passed."
        )

        # Verify planner was called once
        planner.plan.assert_called_once()
        # Verify code generator was called once
        code_generator.generate.assert_called_once()
        # Verify sandbox was called once
        sandbox_manager.run_analysis.assert_called_once()
        # Verify verification was called
        verification_service.verify.assert_called_once()

    def test_chart_spec_passed_through(self):
        """A validated chart spec from the sandbox is passed through unchanged."""
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.return_value = _make_plan()

        code_generator = AsyncMock(spec=CodeGenerationService)
        code_generator.generate = AsyncMock(
            return_value=_make_code_response(verification_requested=False)
        )

        chart_spec = ChartSpec(
            chart_type="bar",
            title="Revenue by city",
            x_column="city",
            y_column="revenue",
            data=[
                {"city": "NYC", "revenue": 400.0},
                {"city": "LA", "revenue": 250.0},
            ],
        )
        sandbox_manager = AsyncMock(spec=SandboxManager)
        sandbox_manager.run_analysis = AsyncMock(
            return_value=_make_sandbox_output(
                result=[
                    {"city": "NYC", "revenue": 400.0},
                    {"city": "LA", "revenue": 250.0},
                ],
                chart_spec=chart_spec,
            )
        )

        verification_service = AsyncMock(spec=VerificationService)

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        result = _run(
            orchestrator.run_analysis(
                db=MagicMock(),
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="What is total revenue by city?",
            )
        )

        assert result.status == "completed"
        # The validated chart spec is passed straight through.
        assert result.chart_spec is not None
        assert result.chart_spec.chart_type == "bar"
        assert result.chart_spec.title == "Revenue by city"
        assert result.chart_spec.x_column == "city"
        assert result.chart_spec.y_column == "revenue"
        assert len(result.chart_spec.data) == 2

        # The table reflects the tabular sandbox result.
        assert result.table is not None
        assert result.table.columns == ["city", "revenue"]
        assert result.table.rows == [["NYC", "400.0"], ["LA", "250.0"]]

        # No verification was requested.
        assert result.verification is None
        assert result.method_details is not None
        assert (
            "No independent verification was performed for this result."
            in result.method_details.limitations
        )

    def test_verification_called_with_valid_signature(self):
        """The orchestrator must call verify() with only supported arguments.

        Uses a strict stand-in with the real method signature instead of an
        AsyncMock, so an unexpected keyword (e.g. a removed parameter) fails
        the test instead of being silently accepted.
        """

        class _StrictVerifier:
            def __init__(self):
                self.calls: list[dict] = []

            async def verify(
                self,
                *,
                metric_name: str,
                primary_value,
                storage_key=None,
                tolerance=None,
            ) -> VerificationResult:
                self.calls.append(
                    {
                        "metric_name": metric_name,
                        "primary_value": primary_value,
                        "storage_key": storage_key,
                        "tolerance": tolerance,
                    }
                )
                return VerificationResult(
                    metric_name=metric_name,
                    primary_method="sandbox",
                    independent_method="duckdb",
                    primary_value_json=primary_value,
                    independent_value_json=primary_value,
                    comparison_status="verified",
                    tolerance_json=None,
                    explanation="Matched.",
                )

        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.return_value = _make_plan()

        code_generator = AsyncMock(spec=CodeGenerationService)
        code_generator.generate = AsyncMock(return_value=_make_code_response())

        sandbox_manager = AsyncMock(spec=SandboxManager)
        sandbox_manager.run_analysis = AsyncMock(
            return_value=_make_sandbox_output(result={"revenue": 400.0})
        )

        verifier = _StrictVerifier()
        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verifier,
        )

        result = _run(
            orchestrator.run_analysis(
                db=MagicMock(),
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="What is total revenue?",
            )
        )

        assert result.status == "completed"
        assert len(verifier.calls) == 1
        assert verifier.calls[0]["metric_name"] == "revenue_by_city"
        assert verifier.calls[0]["primary_value"] == {"revenue": 400.0}
        assert verifier.calls[0]["storage_key"] == dataset.storage_key


class TestOrchestratorClarification:
    """Clarification request from planner."""

    def test_clarification_request(self):
        """When planner returns needs_clarification=True, return clarification."""
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.return_value = _make_plan(
            needs_clarification=True,
            clarifying_question="Which column should be aggregated?",
        )

        code_generator = AsyncMock(spec=CodeGenerationService)
        sandbox_manager = AsyncMock(spec=SandboxManager)
        verification_service = AsyncMock(spec=VerificationService)

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        db = MagicMock()

        result = _run(
            orchestrator.run_analysis(
                db=db,
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="Do the math?",
            )
        )

        assert result.status == "needs_clarification"
        assert result.answer is None
        assert result.error_message == "Which column should be aggregated?"
        assert result.attempt_count == 0

        # Code generator should NOT be called
        code_generator.generate.assert_not_called()
        sandbox_manager.run_analysis.assert_not_called()


class TestOrchestratorPolicyViolation:
    """PolicyViolationError is terminal - not retried."""

    def test_policy_violation_not_retried(self):
        """Unsafe code generation is blocked and not retried."""
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.return_value = _make_plan()

        code_generator = AsyncMock(spec=CodeGenerationService)
        code_generator.generate = AsyncMock(
            side_effect=PolicyViolationError(
                "Import of 'os' is not allowed.",
                construct="disallowed_import",
            )
        )

        sandbox_manager = AsyncMock(spec=SandboxManager)
        verification_service = AsyncMock(spec=VerificationService)

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        db = MagicMock()

        result = _run(
            orchestrator.run_analysis(
                db=db,
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="Delete all files",
            )
        )

        assert result.status == "blocked"
        assert result.answer is None
        assert "policy violation" in result.error_message.lower()
        assert result.attempt_count == 1

        # Should NOT retry - only 1 attempt
        assert code_generator.generate.call_count == 1


class TestOrchestratorSandboxExecutionError:
    """SandboxExecutionError is retryable."""

    def test_sandbox_execution_error_retried_then_succeeds(self):
        """Sandbox failure on first attempt, success on second."""
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.return_value = _make_plan()

        code_generator = AsyncMock(spec=CodeGenerationService)
        code_generator.generate = AsyncMock(return_value=_make_code_response())

        sandbox_manager = AsyncMock(spec=SandboxManager)
        sandbox_output_ok = _make_sandbox_output(
            result={"city": "NYC", "revenue": 400.0},
        )
        sandbox_manager.run_analysis = AsyncMock(
            side_effect=[
                SandboxExecutionError("Container exited with code 1"),
                sandbox_output_ok,
            ]
        )

        verification_service = AsyncMock(spec=VerificationService)
        verification_service.verify.return_value = VerificationResult(
            metric_name="revenue_by_city",
            primary_method="sandbox",
            independent_method=None,
            primary_value_json={"city": "NYC", "revenue": 400.0},
            independent_value_json=None,
            comparison_status="verified",
            tolerance_json=None,
            explanation="Verified.",
        )

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        db = MagicMock()

        result = _run(
            orchestrator.run_analysis(
                db=db,
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="What is total revenue by city?",
            )
        )

        assert result.status == "completed"
        assert result.attempt_count == 2  # Failed once, succeeded on 2nd
        assert result.verification_status == "verified"
        assert code_generator.generate.call_count == 2  # Called once per attempt
        assert sandbox_manager.run_analysis.call_count == 2


class TestOrchestratorTimeout:
    """SandboxTimeoutError is retryable."""

    def test_timeout_retried_then_succeeds(self):
        """Timeout on first attempt, success on second."""
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.return_value = _make_plan()

        code_generator = AsyncMock(spec=CodeGenerationService)
        code_generator.generate = AsyncMock(return_value=_make_code_response())

        sandbox_manager = AsyncMock(spec=SandboxManager)
        sandbox_manager.run_analysis = AsyncMock(
            side_effect=[
                SandboxTimeoutError("Job exceeded 20s timeout"),
                _make_sandbox_output(result={"city": "NYC", "revenue": 400.0}),
            ]
        )

        verification_service = AsyncMock(spec=VerificationService)
        verification_service.verify.return_value = VerificationResult(
            metric_name="revenue_by_city",
            primary_method="sandbox",
            independent_method=None,
            primary_value_json={"city": "NYC", "revenue": 400.0},
            independent_value_json=None,
            comparison_status="verified",
            tolerance_json=None,
            explanation="Verified.",
        )

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        db = MagicMock()

        result = _run(
            orchestrator.run_analysis(
                db=db,
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="What is total revenue by city?",
            )
        )

        assert result.status == "completed"
        assert result.attempt_count == 2
        assert result.verification_status == "verified"


class TestOrchestratorMaxAttemptsExhausted:
    """All MAX_AGENT_ATTEMPTS fail."""

    def test_all_attempts_fail(self):
        """Sandbox fails on every attempt - returns failed status."""
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.return_value = _make_plan()

        code_generator = AsyncMock(spec=CodeGenerationService)
        code_generator.generate = AsyncMock(return_value=_make_code_response())

        sandbox_manager = AsyncMock(spec=SandboxManager)
        sandbox_manager.run_analysis = AsyncMock(
            side_effect=SandboxExecutionError(
                "Container exited with code 1"
            )
        )

        verification_service = AsyncMock(spec=VerificationService)

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        db = MagicMock()

        result = _run(
            orchestrator.run_analysis(
                db=db,
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="What is total revenue by city?",
            )
        )

        assert result.status == "failed"
        assert result.answer is None
        assert result.attempt_count == settings.MAX_AGENT_ATTEMPTS
        assert "failed after" in result.error_message.lower()
        assert str(settings.MAX_AGENT_ATTEMPTS) in result.error_message


class TestOrchestratorProviderError:
    """GeminiProviderError is retryable."""

    def test_provider_error_retried_then_succeeds(self):
        """Provider error on first attempt, success on second."""
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.side_effect = [
            GeminiProviderError("Request timed out", status_code=504),
            _make_plan(),
        ]

        code_generator = AsyncMock(spec=CodeGenerationService)
        code_generator.generate = AsyncMock(return_value=_make_code_response())

        sandbox_manager = AsyncMock(spec=SandboxManager)
        sandbox_manager.run_analysis = AsyncMock(
            return_value=_make_sandbox_output(
                result={"city": "NYC", "revenue": 400.0}
            )
        )

        verification_service = AsyncMock(spec=VerificationService)
        verification_service.verify.return_value = VerificationResult(
            metric_name="revenue_by_city",
            primary_method="sandbox",
            independent_method=None,
            primary_value_json={"city": "NYC", "revenue": 400.0},
            independent_value_json=None,
            comparison_status="verified",
            tolerance_json=None,
            explanation="Verified.",
        )

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        db = MagicMock()

        result = _run(
            orchestrator.run_analysis(
                db=db,
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="What is total revenue by city?",
            )
        )

        assert result.status == "completed"
        assert result.attempt_count == 2
        assert result.verification_status == "verified"


class TestOrchestratorPlannerMalformed:
    """MalformedPlanError from planner."""

    def test_planner_malformed_response(self):
        """Planner returns malformed JSON - failed status."""
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.side_effect = MalformedPlanError("Invalid JSON")

        code_generator = AsyncMock(spec=CodeGenerationService)
        sandbox_manager = AsyncMock(spec=SandboxManager)
        verification_service = AsyncMock(spec=VerificationService)

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        db = MagicMock()

        result = _run(
            orchestrator.run_analysis(
                db=db,
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="What is total revenue?",
            )
        )

        assert result.status == "failed"
        assert result.answer is None
        assert "planning" in result.error_message.lower()


class TestOrchestratorMalformedCode:
    """MalformedCodeError from code generator."""

    def test_code_generator_malformed(self):
        """Code generator returns malformed JSON - failed status."""
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.return_value = _make_plan()

        code_generator = AsyncMock(spec=CodeGenerationService)
        code_generator.generate = AsyncMock(
            side_effect=MalformedCodeError("Model returned invalid JSON")
        )

        sandbox_manager = AsyncMock(spec=SandboxManager)
        verification_service = AsyncMock(spec=VerificationService)

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        db = MagicMock()

        result = _run(
            orchestrator.run_analysis(
                db=db,
                user=user,
                dataset=dataset,
                conversation=conversation,
                question="What is total revenue?",
            )
        )

        assert result.status == "failed"
        assert result.answer is None


class TestOrchestratorOwnershipEnforcement:
    """Ownership is enforced - user cannot analyze others' datasets."""

    def test_dataset_not_owned_by_user(self):
        """Users cannot run sandbox jobs on datasets they don't own."""
        user_a = _make_user()
        user_b = _make_user(user_id="bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
        dataset = _make_dataset(user_b)
        conversation = _make_conversation(user_a, dataset)

        planner = AsyncMock(spec=PlannerService)
        planner.plan.return_value = _make_plan()
        code_generator = AsyncMock(spec=CodeGenerationService)
        sandbox_manager = AsyncMock(spec=SandboxManager)
        sandbox_manager.run_analysis = AsyncMock(
            return_value=_make_sandbox_output(result={"city": "NYC", "revenue": 400.0})
        )
        verification_service = AsyncMock(spec=VerificationService)

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
        )

        db = MagicMock()

        result = _run(
            orchestrator.run_analysis(
                db=db,
                user=user_a,
                dataset=dataset,
                conversation=conversation,
                question="What is total revenue?",
            )
        )

        # SandboxManager enforces ownership - should fail
        assert result.status == "failed"
        assert result.attempt_count == 0  # No code generation attempted


class TestOrchestratorCacheHit:
    """A verified cached result returns the full structured response."""

    def test_cache_hit_restores_structured_result(self):
        user = _make_user()
        dataset = _make_dataset(user)
        conversation = _make_conversation(user, dataset)

        cached_payload = {
            "answer": "The average age is 27.5.",
            "verification_status": "verified",
            "table": {
                "columns": ["Value"],
                "rows": [["27.5"]],
                "truncated": False,
            },
            "chart_spec": None,
            "method_details": {
                "intent": "descriptive_statistics",
                "understood_question": "Average age",
                "assumptions": [],
                "required_columns": ["age"],
                "steps": ["Mean of age"],
                "limitations": [],
            },
            "verification": {
                "metric_name": "mean_age",
                "primary_value": 27.5,
                "independent_value": 27.5,
                "comparison_status": "verified",
                "explanation": "Matched.",
            },
            "verification_record": {
                "metric_name": "mean_age",
                "primary_method": "sandbox",
                "independent_method": "duckdb",
                "primary_value_json": 27.5,
                "independent_value_json": 27.5,
                "comparison_status": "verified",
                "tolerance_json": None,
                "explanation": "Matched.",
            },
            "generated_code": "result = {'Value': 27.5}",
        }

        db = MagicMock()
        with patch(
            "app.services.orchestrator.service.CacheService"
        ) as cache_cls:
            cache_cls.return_value.get.return_value = (cached_payload, None)
            result = _run(
                OrchestratorService(
                    planner=AsyncMock(spec=PlannerService),
                    code_generator=AsyncMock(spec=CodeGenerationService),
                    sandbox_manager=AsyncMock(spec=SandboxManager),
                    verification_service=AsyncMock(spec=VerificationService),
                ).run_analysis(
                    db=db,
                    user=user,
                    dataset=dataset,
                    conversation=conversation,
                    question="What is the average age?",
                )
            )

        assert result.status == "completed"
        assert result.answer == "The average age is 27.5."
        assert result.verification_status == "verified"
        assert result.table is not None
        assert result.table.rows == [["27.5"]]
        assert result.method_details is not None
        assert result.method_details.intent == "descriptive_statistics"
        assert result.verification is not None
        assert result.verification.metric_name == "mean_age"

        added = [
            call.args[0] for call in db.add.call_args_list if call.args
        ]
        verification_rows = [
            obj
            for obj in added
            if obj.__class__.__name__ == "VerificationResult"
        ]
        assert len(verification_rows) == 1
        assert verification_rows[0].comparison_status == "verified"
        logs = [
            obj for obj in added if obj.__class__.__name__ == "ExecutionLog"
        ]
        assert len(logs) == 1
        assert logs[0].execution_status == "cached"
