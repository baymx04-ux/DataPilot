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
from unittest.mock import AsyncMock, MagicMock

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
from app.services.sandbox.output import SandboxOutput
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

        # Verify planner was called once
        planner.plan.assert_called_once()
        # Verify code generator was called once
        code_generator.generate.assert_called_once()
        # Verify sandbox was called once
        sandbox_manager.run_analysis.assert_called_once()
        # Verify verification was called
        verification_service.verify.assert_called_once()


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
