"""Controlled agent orchestrator for DataPilot.

The orchestrator implements the full analysis pipeline:

    INSPECT → PLAN → GENERATE → VALIDATE → EXECUTE → OBSERVE → VERIFY →
    RESPOND → FINISH

The orchestrator controls all state transitions. The model (Gemini) is
never allowed to invoke infrastructure actions, choose Docker options,
choose host paths, or bypass policy. All infrastructure decisions are
made by the orchestrator in application code.

Design principles (IMPLEMENTATION_PLAN.md Sections 9.1-9.4):

* The orchestrator never executes code in the FastAPI process. All code
  execution happens in the restricted Docker sandbox via SandboxManager.
* CSV cell contents are treated as untrusted data, never as instructions.
* Only the provided dataset schema/profile and conversation context are
  used; columns are never invented.
* Missing required columns trigger a clarification request rather than
  a guess.
* Model output is validated strictly at every stage.
* MAX_AGENT_ATTEMPTS bounds the retry loop.
* Unsafe-code rejections (PolicyViolationError) are NOT retried by
  weakening security - they are terminal.
* Provider and sandbox failures are handled honestly and reported to
  the user.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from app.core.config import settings
from app.database.models.analysis_run import AnalysisRun
from app.database.models.conversation import Conversation
from app.database.models.dataset import Dataset
from app.database.models.execution_log import ExecutionLog
from app.database.models.message import Message
from app.database.models.user import User
from app.database.models.verification_result import (
    VerificationResult as VerificationResultRecord,
)
from app.services.ai.code_generator import CodeGenerationService
from app.services.ai.exceptions import (
    CodeGenerationError,
    GeminiProviderError,
    MalformedCodeError,
    OversizedCodeError,
    PolicyViolationError,
)
from app.services.ai.planner import (
    MalformedPlanError,
    MissingColumnsError,
    PlanningError,
    PlannerService,
)
from app.services.ai.schemas import CodeGenerationResponse
from app.services.ai.schemas import PlanResponse
from app.services.cache.service import CacheService
from app.services.datasets.service import (
    ensure_dataset_profile,
    extract_sample_values,
    parse_json_field,
    profile_needs_refresh,
)
from app.services.orchestrator.response_composer import ResponseComposer
from app.services.orchestrator.result_view import (
    build_method_details,
    build_table,
    build_verification_details,
)
from app.services.orchestrator.schemas import (
    AnalysisRunResponse,
    MethodDetails,
    TableData,
    VerificationDetails,
)
from app.services.sandbox.exceptions import (
    SandboxConfigurationError,
    SandboxError,
    SandboxExecutionError,
    SandboxOutputError,
    SandboxTimeoutError,
)
from app.services.sandbox.manager import SandboxManager
from app.services.sandbox.output import (
    ChartSpec,
    SandboxOutput,
    validate_sandbox_output,
)
from app.services.verification.service import VerificationResult, VerificationService

logger = logging.getLogger(__name__)


class OrchestratorError(Exception):
    """Base exception for orchestrator errors."""


class ClarificationRequiredError(OrchestratorError):
    """Raised when the planner requests user clarification."""

    def __init__(self, clarifying_question: str) -> None:
        self.clarifying_question = clarifying_question
        super().__init__(f"Clarification required: {clarifying_question}")


class OrchestratorService:
    """Controlled agent orchestrator for DataPilot analysis.

    Coordinates the full analysis pipeline: planner → code generator →
    sandbox executor → verifier → response composer.

    Args:
        planner: PlannerService instance for generating analysis plans.
        code_generator: CodeGenerationService instance for generating
            sandbox-safe Python code.
        sandbox_manager: SandboxManager instance for executing code in
            the restricted Docker sandbox.
        verification_service: VerificationService instance for
            independently verifying analysis results.
    """

    def __init__(
        self,
        planner: PlannerService,
        code_generator: CodeGenerationService,
        sandbox_manager: SandboxManager,
        verification_service: VerificationService,
        response_composer: ResponseComposer | None = None,
    ) -> None:
        self._planner = planner
        self._code_generator = code_generator
        self._sandbox_manager = sandbox_manager
        self._verification_service = verification_service
        self._response_composer = response_composer or ResponseComposer()

    async def run_analysis(
        self,
        *,
        db,
        user: User,
        dataset: Dataset,
        conversation: Conversation,
        question: str,
    ) -> AnalysisRunResponse:
        """Run the full analysis pipeline.

        This is the single entry point for orchestrated analysis. It
        coordinates all stages: inspect → plan → generate → validate →
        execute → observe → verify → respond → finish.

        Args:
            db: SQLAlchemy database session.
            user: The authenticated user (ownership enforced).
            dataset: The dataset to analyze (ownership enforced).
            conversation: The conversation to attach the analysis run to.
            question: The user's natural-language question.

        Returns:
            An AnalysisRunResponse with the run status, answer, and any
            error information.
        """
        # Create the analysis run record
        analysis_run = AnalysisRun(
            id=uuid.uuid4(),
            conversation_id=conversation.id,
            user_message_id=None,
            status="queued",
            question=question,
            attempt_count=0,
            started_at=datetime.now(timezone.utc),
        )
        db.add(analysis_run)
        db.flush()

        # ── CACHE CHECK ────────────────────────────────────────────────
        # Return cached result if available and valid. Only fully verified
        # results are cached, so a cache hit means we can skip the pipeline.
        cache_service = CacheService(db=db)
        cached_answer, miss_reason = cache_service.get(
            user=user,
            dataset=dataset,
            question=question,
        )
        if cached_answer is not None:
            analysis_run.status = "completed"
            analysis_run.final_answer = cached_answer.get("answer")
            analysis_run.verification_status = cached_answer.get(
                "verification_status"
            )
            analysis_run.completed_at = datetime.now(timezone.utc)
            db.add(analysis_run)

            raw_table = cached_answer.get("table")
            cached_table = (
                TableData.model_validate(raw_table) if raw_table else None
            )
            raw_chart = cached_answer.get("chart_spec")
            cached_chart = (
                ChartSpec.model_validate(raw_chart) if raw_chart else None
            )
            raw_methods = cached_answer.get("method_details")
            cached_methods = (
                MethodDetails.model_validate(raw_methods) if raw_methods else None
            )
            raw_verification = cached_answer.get("verification")
            cached_verification = (
                VerificationDetails.model_validate(raw_verification)
                if raw_verification
                else None
            )

            # Persist the verification evidence attached to the cached
            # result so the verification endpoint stays consistent.
            verification_record = cached_answer.get("verification_record")
            if isinstance(verification_record, dict):
                db.add(
                    VerificationResultRecord(
                        id=uuid.uuid4(),
                        analysis_run_id=analysis_run.id,
                        metric_name=str(
                            verification_record.get("metric_name", "unknown")
                        ),
                        primary_method=verification_record.get(
                            "primary_method"
                        ),
                        independent_method=verification_record.get(
                            "independent_method"
                        ),
                        primary_value_json=verification_record.get(
                            "primary_value_json"
                        ),
                        independent_value_json=verification_record.get(
                            "independent_value_json"
                        ),
                        comparison_status=str(
                            verification_record.get(
                                "comparison_status",
                                analysis_run.verification_status or "unverified",
                            )
                        ),
                        tolerance_json=verification_record.get(
                            "tolerance_json"
                        ),
                        explanation=verification_record.get("explanation"),
                    )
                )

            cached_code = cached_answer.get("generated_code") or ""
            if cached_code:
                await self._record_execution_log(
                    db=db,
                    analysis_run=analysis_run,
                    attempt_number=analysis_run.attempt_count,
                    generated_code=cached_code,
                    execution_status="cached",
                )

            db.commit()
            return AnalysisRunResponse(
                run_id=str(analysis_run.id),
                status="completed",
                answer=cached_answer.get("answer"),
                verification_status=cached_answer.get("verification_status"),
                error_message=None,
                attempt_count=analysis_run.attempt_count,
                conversation_id=str(conversation.id),
                table=cached_table,
                chart_spec=cached_chart,
                method_details=cached_methods,
                verification=cached_verification,
            )

        try:
            result = await self._execute_pipeline(
                db=db,
                user=user,
                dataset=dataset,
                conversation=conversation,
                analysis_run=analysis_run,
                question=question,
            )
            db.commit()
            return result
        except Exception:
            db.rollback()
            raise

    async def _execute_pipeline(
        self,
        *,
        db,
        user: User,
        dataset: Dataset,
        conversation: Conversation,
        analysis_run: AnalysisRun,
        question: str,
    ) -> AnalysisRunResponse:
        """Execute the full agent pipeline."""

        # ── INSPECT ──────────────────────────────────────────────────
        # Load dataset schema/profile (structural metadata only)
        schema = parse_json_field(dataset.schema_json)
        profile = parse_json_field(dataset.profile_json)
        if profile_needs_refresh(dataset):
            schema, profile = ensure_dataset_profile(db, dataset)
        sample_values = extract_sample_values(profile)

        # Enforce ownership: dataset must belong to the authenticated user
        if dataset.user_id != user.id:
            await self._record_failure(
                db=db,
                analysis_run=analysis_run,
                error_code="ownership_violation",
                error_message="Dataset does not belong to the authenticated user",
            )
            return AnalysisRunResponse(
                run_id=str(analysis_run.id),
                status="failed",
                answer=None,
                verification_status=None,
                error_message="Dataset does not belong to the authenticated user",
                attempt_count=0,
                conversation_id=str(conversation.id),
            )

        # ── PLAN → GENERATE → VALIDATE → EXECUTE → OBSERVE → VERIFY →
        #     RESPOND → FINISH ────────────────────────────────────────
        # Retry loop bounded by MAX_AGENT_ATTEMPTS
        last_error: Exception | None = None

        for attempt in range(1, settings.MAX_AGENT_ATTEMPTS + 1):
            db.add(analysis_run)
            db.flush()

            try:
                # ── PLAN ─────────────────────────────────────────────
                # Call the structured Gemini planner
                try:
                    plan = await self._planner.plan(
                        user_question=question,
                        schema=schema,
                        sample_values=sample_values,
                    )
                except MissingColumnsError as exc:
                    # Required columns missing from schema - clarification needed
                    await self._record_failure(
                        db=db,
                        analysis_run=analysis_run,
                        error_code="missing_columns",
                        error_message=str(exc),
                    )
                    return AnalysisRunResponse(
                        run_id=str(analysis_run.id),
                        status="needs_clarification",
                        answer=None,
                        verification_status=None,
                        error_message=str(exc),
                        attempt_count=analysis_run.attempt_count,
                        conversation_id=str(conversation.id),
                    )
                except MalformedPlanError as exc:
                    await self._record_failure(
                        db=db,
                        analysis_run=analysis_run,
                        error_code="planning_error",
                        error_message=str(exc),
                    )
                    return AnalysisRunResponse(
                        run_id=str(analysis_run.id),
                        status="failed",
                        answer=None,
                        verification_status=None,
                        error_message=f"Planning failed: {exc}",
                        attempt_count=analysis_run.attempt_count,
                        conversation_id=str(conversation.id),
                    )
                except PlanningError as exc:
                    await self._record_failure(
                        db=db,
                        analysis_run=analysis_run,
                        error_code="planning_error",
                        error_message=str(exc),
                    )
                    return AnalysisRunResponse(
                        run_id=str(analysis_run.id),
                        status="failed",
                        answer=None,
                        verification_status=None,
                        error_message=f"Planning failed: {exc}",
                        attempt_count=analysis_run.attempt_count,
                        conversation_id=str(conversation.id),
                    )
                except GeminiProviderError as exc:
                    # Provider error during planning - retryable
                    last_error = exc
                    await self._record_execution_log(
                        db=db,
                        analysis_run=analysis_run,
                        attempt_number=attempt,
                        generated_code="",
                        execution_status="error",
                        error_message=str(exc),
                    )
                    continue

                # Check if clarification is required
                if plan.needs_clarification:
                    await self._record_clarification(
                        db=db,
                        analysis_run=analysis_run,
                        clarifying_question=plan.clarifying_question or "",
                    )
                    return AnalysisRunResponse(
                        run_id=str(analysis_run.id),
                        status="needs_clarification",
                        answer=None,
                        verification_status=None,
                        error_message=plan.clarifying_question,
                        attempt_count=analysis_run.attempt_count,
                        conversation_id=str(conversation.id),
                    )

                # Now count the attempt since we're doing actual work
                analysis_run.attempt_count = attempt
                db.add(analysis_run)
                db.flush()

                # ── GENERATE ─────────────────────────────────────────
                code_response: CodeGenerationResponse = (
                    await self._code_generator.generate(
                        user_question=question,
                        plan=plan.model_dump(),
                        schema=schema,
                        sample_values=sample_values,
                    )
                )

                # ── VALIDATE ─────────────────────────────────────────
                # Already done by CodeGenerationService:
                #   - Pydantic schema validation (extra='forbid')
                #   - Code size bound (MAX_CODE_SIZE)
                #   - AST syntax validation
                #   - Import policy (only pandas as pd, duckdb as ddb)
                #   - No dangerous constructs (exec/eval/compile/open,
                #     dunder access, dangerous modules)
                # PolicyViolationError means the code is unsafe and must
                # NOT be retried by weakening security.

                # ── EXECUTE ──────────────────────────────────────────
                # Submit to trusted sandbox manager. All container
                # restrictions are enforced by SandboxManager.
                try:
                    if inspect.iscoroutinefunction(
                        self._sandbox_manager.run_analysis
                    ):
                        raw_sandbox_result = (
                            await self._sandbox_manager.run_analysis(
                                user=user,
                                dataset=dataset,
                                code=code_response.code,
                            )
                        )
                    else:
                        raw_sandbox_result = await asyncio.to_thread(
                            self._sandbox_manager.run_analysis,
                            user=user,
                            dataset=dataset,
                            code=code_response.code,
                        )
                        if inspect.isawaitable(raw_sandbox_result):
                            raw_sandbox_result = await raw_sandbox_result
                    sandbox_output: SandboxOutput = (
                        raw_sandbox_result
                        if isinstance(raw_sandbox_result, SandboxOutput)
                        else SandboxOutput.model_validate(raw_sandbox_result)
                    )
                except SandboxTimeoutError as exc:
                    last_error = exc
                    await self._record_execution_log(
                        db=db,
                        analysis_run=analysis_run,
                        attempt_number=attempt,
                        generated_code=code_response.code,
                        execution_status="timeout",
                        error_message=str(exc),
                    )
                    # Timeout is retryable
                    continue
                except SandboxExecutionError as exc:
                    last_error = exc
                    await self._record_execution_log(
                        db=db,
                        analysis_run=analysis_run,
                        attempt_number=attempt,
                        generated_code=code_response.code,
                        execution_status="error",
                        error_message=str(exc),
                        exit_code=1,
                    )
                    # Sandbox execution failure is retryable
                    continue
                except SandboxConfigurationError as exc:
                    # Sandbox configuration error - not retryable
                    await self._record_execution_log(
                        db=db,
                        analysis_run=analysis_run,
                        attempt_number=attempt,
                        generated_code=code_response.code,
                        execution_status="error",
                        error_message=str(exc),
                    )
                    await self._record_failure(
                        db=db,
                        analysis_run=analysis_run,
                        error_code="sandbox_configuration_error",
                        error_message=str(exc),
                    )
                    return AnalysisRunResponse(
                        run_id=str(analysis_run.id),
                        status="failed",
                        answer=None,
                        verification_status=None,
                        error_message=f"Sandbox configuration error: {exc}",
                        attempt_count=analysis_run.attempt_count,
                        conversation_id=str(conversation.id),
                    )
                except SandboxError as exc:
                    # Generic sandbox error - not retryable
                    await self._record_execution_log(
                        db=db,
                        analysis_run=analysis_run,
                        attempt_number=attempt,
                        generated_code=code_response.code,
                        execution_status="error",
                        error_message=str(exc),
                    )
                    await self._record_failure(
                        db=db,
                        analysis_run=analysis_run,
                        error_code="sandbox_error",
                        error_message=str(exc),
                    )
                    return AnalysisRunResponse(
                        run_id=str(analysis_run.id),
                        status="failed",
                        answer=None,
                        verification_status=None,
                        error_message=f"Sandbox error: {exc}",
                        attempt_count=analysis_run.attempt_count,
                        conversation_id=str(conversation.id),
                    )

                # ── OBSERVE ──────────────────────────────────────────
                # SandboxOutput is already validated by validate_sandbox_output
                # inside SandboxManager.run_analysis
                if sandbox_output.status != "ok":
                    last_error = Exception(
                        f"Sandbox execution failed: {sandbox_output.stderr}"
                    )
                    await self._record_execution_log(
                        db=db,
                        analysis_run=analysis_run,
                        attempt_number=attempt,
                        generated_code=code_response.code,
                        stdout=sandbox_output.stdout,
                        stderr=sandbox_output.stderr,
                        exit_code=sandbox_output.exit_code,
                        duration_ms=sandbox_output.duration_ms,
                        execution_status="error",
                        error_message=sandbox_output.stderr
                        or "Execution failed",
                    )
                    # Sandbox execution error is retryable
                    continue

                # ── VERIFY ───────────────────────────────────────────
                # Call verification service for eligible results
                verification_status: str | None = None
                verification_result_obj: VerificationResult | None = None
                if code_response.verification_request.requested:
                    metrics = code_response.verification_request.metrics
                    metric_name = metrics[0] if metrics else "default"
                    verification_result: VerificationResult = await (
                        self._verification_service.verify(
                            metric_name=metric_name,
                            primary_value=sandbox_output.result,
                            storage_key=dataset.storage_key,
                            tolerance=None,
                        )
                    )
                    verification_result_obj = verification_result
                    verification_status = verification_result.comparison_status

                    # Persist the verification evidence for audit and for
                    # the /analysis/{run_id}/verification endpoint.
                    db.add(
                        VerificationResultRecord(
                            id=uuid.uuid4(),
                            analysis_run_id=analysis_run.id,
                            metric_name=verification_result.metric_name,
                            primary_method=verification_result.primary_method,
                            independent_method=(
                                verification_result.independent_method
                            ),
                            primary_value_json=(
                                verification_result.primary_value_json
                            ),
                            independent_value_json=(
                                verification_result.independent_value_json
                            ),
                            comparison_status=(
                                verification_result.comparison_status
                            ),
                            tolerance_json=verification_result.tolerance_json,
                            explanation=verification_result.explanation,
                        )
                    )
                    db.flush()

                # ── RESPOND ──────────────────────────────────────────
                # Compose response only from actual execution output and
                # verification evidence using the dedicated composer.
                answer = self._response_composer.compose(
                    question=question,
                    schema=schema,
                    plan=plan,
                    code_explanation=code_response.explanation,
                    sandbox_output=sandbox_output,
                    verification_result=verification_result_obj,
                )

                # Build display-ready views from actual execution output.
                # Nothing here is fabricated: the table is a projection of
                # the sandbox result, the chart is the validated chart_spec,
                # and method details come from the approved plan.
                table = build_table(sandbox_output.result)
                method_details = build_method_details(
                    plan=plan,
                    sandbox_output=sandbox_output,
                    verification=verification_result_obj,
                )
                verification_details = build_verification_details(
                    verification_result_obj
                )

                # ── FINISH ───────────────────────────────────────────
                # Persist the successful attempt's code and execution
                # evidence so /analysis/{run_id}/code is available.
                await self._record_execution_log(
                    db=db,
                    analysis_run=analysis_run,
                    attempt_number=attempt,
                    generated_code=code_response.code,
                    stdout=sandbox_output.stdout,
                    stderr=sandbox_output.stderr,
                    exit_code=sandbox_output.exit_code,
                    duration_ms=sandbox_output.duration_ms,
                    execution_status="success",
                )

                # Persist run status and results
                analysis_run.status = "completed"
                analysis_run.final_answer = answer
                analysis_run.verification_status = verification_status
                analysis_run.completed_at = datetime.now(timezone.utc)
                analysis_run.duration_ms = sandbox_output.duration_ms
                db.add(analysis_run)
                db.flush()

                # ── CACHE STORE ────────────────────────────────────────
                # Only cache successful, fully-verified results. Never cache
                # failures, rejections, clarifications, or incomplete
                # verification results.
                if verification_status == "verified":
                    cache_service = CacheService(db=db)
                    cache_service.set(
                        user=user,
                        dataset=dataset,
                        question=question,
                        answer={
                            "answer": answer,
                            "verification_status": verification_status,
                            "table": (
                                table.model_dump() if table is not None else None
                            ),
                            "chart_spec": (
                                sandbox_output.chart_spec.model_dump()
                                if sandbox_output.chart_spec is not None
                                else None
                            ),
                            "method_details": method_details.model_dump(),
                            "verification": (
                                verification_details.model_dump()
                                if verification_details is not None
                                else None
                            ),
                            "verification_record": (
                                {
                                    "metric_name": verification_result_obj.metric_name,
                                    "primary_method": verification_result_obj.primary_method,
                                    "independent_method": verification_result_obj.independent_method,
                                    "primary_value_json": verification_result_obj.primary_value_json,
                                    "independent_value_json": verification_result_obj.independent_value_json,
                                    "comparison_status": verification_result_obj.comparison_status,
                                    "tolerance_json": verification_result_obj.tolerance_json,
                                    "explanation": verification_result_obj.explanation,
                                }
                                if verification_result_obj is not None
                                else None
                            ),
                            "generated_code": code_response.code,
                        },
                        verification_status=verification_status,
                    )

                return AnalysisRunResponse(
                    run_id=str(analysis_run.id),
                    status="completed",
                    answer=answer,
                    verification_status=verification_status,
                    error_message=None,
                    attempt_count=analysis_run.attempt_count,
                    conversation_id=str(conversation.id),
                    table=table,
                    chart_spec=sandbox_output.chart_spec,
                    method_details=method_details,
                    verification=verification_details,
                )

            except PolicyViolationError as exc:
                # Unsafe code - do NOT retry by weakening security.
                # This is a security boundary violation.
                await self._record_execution_log(
                    db=db,
                    analysis_run=analysis_run,
                    attempt_number=attempt,
                    generated_code="",
                    execution_status="blocked",
                    error_message=str(exc),
                )
                await self._record_failure(
                    db=db,
                    analysis_run=analysis_run,
                    error_code="policy_violation",
                    error_message=str(exc),
                )
                return AnalysisRunResponse(
                    run_id=str(analysis_run.id),
                    status="blocked",
                    answer=None,
                    verification_status=None,
                    error_message=(
                        f"Code generation policy violation: {exc}"
                    ),
                    attempt_count=analysis_run.attempt_count,
                    conversation_id=str(conversation.id),
                )

            except (MalformedCodeError, OversizedCodeError) as exc:
                # Code generation/schema error - retryable attempt
                last_error = exc
                await self._record_execution_log(
                    db=db,
                    analysis_run=analysis_run,
                    attempt_number=attempt,
                    generated_code="",
                    execution_status="error",
                    error_message=str(exc),
                )
                continue

            except GeminiProviderError as exc:
                # Provider failure - retryable (timeout/failure errors)
                last_error = exc
                await self._record_execution_log(
                    db=db,
                    analysis_run=analysis_run,
                    attempt_number=attempt,
                    generated_code="",
                    execution_status="error",
                    error_message=str(exc),
                )
                continue

        # ── All attempts exhausted ───────────────────────────────────
        await self._record_failure(
            db=db,
            analysis_run=analysis_run,
            error_code="max_attempts_exhausted",
            error_message=(
                f"Analysis failed after {settings.MAX_AGENT_ATTEMPTS} "
                f"attempts. Last error: {last_error}"
            ),
        )
        return AnalysisRunResponse(
            run_id=str(analysis_run.id),
            status="failed",
            answer=None,
            verification_status=None,
            error_message=(
                f"Analysis failed after {settings.MAX_AGENT_ATTEMPTS} "
                f"attempts. Last error: {last_error}"
            ),
            attempt_count=analysis_run.attempt_count,
            conversation_id=str(conversation.id),
        )

    # ── Internal helpers ─────────────────────────────────────────────

    async def _record_execution_log(
        self,
        *,
        db,
        analysis_run: AnalysisRun,
        attempt_number: int,
        generated_code: str,
        execution_status: str,
        stdout: str | None = None,
        stderr: str | None = None,
        exit_code: int | None = None,
        duration_ms: int | None = None,
        error_message: str | None = None,
    ) -> None:
        """Persist an execution log entry for an analysis attempt."""
        import hashlib as _hashlib

        code_hash = (
            _hashlib.sha256(
                generated_code.encode("utf-8")
            ).hexdigest()
            if generated_code
            else None
        )

        log = ExecutionLog(
            id=uuid.uuid4(),
            analysis_run_id=analysis_run.id,
            attempt_number=attempt_number,
            code_hash=code_hash,
            generated_code=generated_code,
            stdout=stdout,
            stderr=stderr if stderr is not None else error_message,
            exit_code=exit_code,
            execution_status=execution_status,
            duration_ms=duration_ms,
        )
        db.add(log)
        db.flush()

    async def _record_failure(
        self,
        *,
        db,
        analysis_run: AnalysisRun,
        error_code: str,
        error_message: str,
    ) -> None:
        """Record a failure on the analysis run."""
        analysis_run.status = "failed"
        analysis_run.error_code = error_code
        analysis_run.error_message = error_message
        analysis_run.completed_at = datetime.now(timezone.utc)
        db.add(analysis_run)
        db.flush()

    async def _record_clarification(
        self,
        *,
        db,
        analysis_run: AnalysisRun,
        clarifying_question: str,
    ) -> None:
        """Record that clarification is required from the user."""
        analysis_run.status = "needs_clarification"
        analysis_run.error_code = "clarification_required"
        analysis_run.error_message = clarifying_question
        analysis_run.completed_at = datetime.now(timezone.utc)
        db.add(analysis_run)
        db.flush()
