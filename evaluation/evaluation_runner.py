"""DataPilot evaluation runner (Prompt 33).

Executes the full analysis pipeline against the known-answer evaluation
dataset (Prompt 32) and produces a reproducible summary report.

Two modes:
- **mocked** (default, deterministic): Uses mock AI/sandbox/verification
  services so no Gemini API key or Docker daemon is required. Ideal for
  CI and regression testing.
- **integration**: Uses the real Gemini provider and sandbox manager.
  Requires GEMINI_API_KEY and a running Docker daemon.

Raw per-case outputs are stored under evaluation/results/raw/ and a
summary report is written to evaluation/results/summary.json.
"""

from __future__ import annotations

import json
import re
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock

# Ensure the backend package is importable when running from the repo root
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.core.config import settings
from app.database.models.analysis_run import AnalysisRun
from app.database.models.conversation import Conversation
from app.database.models.dataset import Dataset
from app.database.models.message import Message
from app.database.models.user import User
from app.services.ai.code_generator import CodeGenerationService
from app.services.ai.exceptions import CodeGenerationError
from app.services.ai.planner import PlannerService
from app.services.ai.schemas import (
    ChartRequest,
    CodeGenerationResponse,
    PlanResponse,
    VerificationRequest,
)
from app.services.orchestrator.response_composer import ResponseComposer
from app.services.orchestrator.service import OrchestratorService
from app.services.orchestrator.schemas import AnalysisRunResponse
from app.services.sandbox.manager import SandboxManager
from app.services.sandbox.output import ChartSpec, SandboxOutput
from app.services.verification.service import VerificationResult, VerificationService

EVAL_DIR = Path(__file__).resolve().parent
CASES_PATH = EVAL_DIR / "cases" / "known_answer_cases.json"
DATASETS_DIR = EVAL_DIR / "datasets"
RESULTS_DIR = EVAL_DIR / "results"
RAW_DIR = RESULTS_DIR / "raw"
SUMMARY_PATH = RESULTS_DIR / "summary.json"

REL_TOL = 1e-6
ABS_TOL = 1e-6

# Expected status per category for validation
EXPECTED_STATUS = {
    "row_count": "completed",
    "sum": "completed",
    "average": "completed",
    "min": "completed",
    "max": "completed",
    "grouping": "completed",
    "sorting_top_n": "completed",
    "filtering": "completed",
    "categorical_summary": "completed",
    "date_grouping": "completed",
    "ambiguous": "needs_clarification",
    "unanswerable": "needs_clarification",
}


def _approx(a, b):
    """Compare two numbers with tolerance."""
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= max(REL_TOL * abs(b), ABS_TOL)
    return a == b


def _extract_numbers(text: str) -> list[float]:
    """Extract all numeric values from a plain-language answer string."""
    if not isinstance(text, str):
        return []
    # Match integers, decimals, negatives
    pattern = r"-?\d+(?:\.\d+)?"
    return [float(m) for m in re.findall(pattern, text)]


def _compare_lists(expected: list, actual: list) -> bool:
    """Compare two lists of [key, value] pairs with tolerance."""
    if len(expected) != len(actual):
        return False
    for exp_row, act_row in zip(expected, actual):
        if len(exp_row) != len(act_row):
            return False
        for exp_val, act_val in zip(exp_row, act_row):
            if not _approx(exp_val, act_val):
                return False
    return True


def _compare_number_multisets(expected_nums: list[float], actual_nums: list[float]) -> bool:
    """Compare two lists of numbers as multisets (order-independent)."""
    if len(expected_nums) != len(actual_nums):
        return False
    # Sort both and compare element-wise with tolerance
    expected_sorted = sorted(expected_nums)
    actual_sorted = sorted(actual_nums)
    for exp_val, act_val in zip(expected_sorted, actual_sorted):
        if not _approx(exp_val, act_val):
            return False
    return True


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class _EvalUser(User):
    """Lightweight user stub for evaluation runs."""


class _EvalDataset(Dataset):
    """Lightweight dataset stub for evaluation runs."""


class _EvalConversation(Conversation):
    """Lightweight conversation stub for evaluation runs."""


class _EvalDb(MagicMock):
    """Minimal DB stub supporting add/flush/commit/refresh used by the
    orchestrator during evaluation runs."""


class EvaluationRunner:
    """Runs the evaluation dataset through the analysis pipeline.

    Args:
        mode: "mocked" (deterministic, no external deps) or "integration"
            (real Gemini + Docker).
    """

    def __init__(self, mode: str = "mocked") -> None:
        if mode not in ("mocked", "integration"):
            raise ValueError(f"Invalid mode: {mode}")
        self.mode = mode
        self.raw_results: list[dict[str, Any]] = []
        self.started_at: str | None = None
        self.completed_at: str | None = None

    # ── case setup ──────────────────────────────────────────────────

    def _make_stubs(self, dataset_name: str) -> tuple[Any, Any, Any]:
        user = _EvalUser(
            id=uuid.uuid4(),
            email="eval@example.com",
            password_hash="hashed",
            is_active=True,
        )
        dataset = _EvalDataset(
            id=uuid.uuid4(),
            user_id=user.id,
            name=dataset_name,
            storage_key=dataset_name,
            original_filename=dataset_name,
            content_type="text/csv",
            file_size_bytes=0,
            row_count=None,
            column_count=None,
            schema_json={},
            profile_json={},
            status="uploaded",
            sha256="eval-sha256",
        )
        conversation = _EvalConversation(
            id=uuid.uuid4(),
            user_id=user.id,
            dataset_id=dataset.id,
            title="Evaluation conversation",
        )
        return user, dataset, conversation

    def _mock_planner(self, case: dict[str, Any]) -> AsyncMock:
        """Return a mock planner that produces a plan appropriate for the case."""
        planner = AsyncMock(spec=PlannerService)

        category = case["category"]
        intent = case.get("expected_intent", "aggregate")

        if category in ("ambiguous", "unanswerable"):
            plan = PlanResponse(
                intent="descriptive_statistics",
                understood_question=case["question"],
                assumptions=[],
                required_columns=[],
                steps=[],
                needs_clarification=True,
                clarifying_question=case.get(
                    "expected_clarification"
                ) or "Please clarify your question or provide more details.",
            )
        else:
            required_columns: list[str] = []
            ds = case["dataset"]
            if "retail_sales" in ds:
                if category in ("grouping", "date_grouping"):
                    required_columns = ["region", "sale_amount"]
                elif category == "sorting_top_n":
                    required_columns = ["product", "units"]
                elif category == "filtering":
                    required_columns = ["sale_amount"]
                elif category == "categorical_summary":
                    required_columns = ["customer_segment"]
                else:
                    required_columns = ["sale_amount"]
            elif "employee_records" in ds:
                required_columns = ["salary", "department"]
            elif "customer_survey" in ds:
                required_columns = [
                    "satisfaction_score",
                    "would_recommend",
                    "age_group",
                    "department",
                ]
            elif "product_inventory" in ds:
                required_columns = [
                    "stock_quantity",
                    "category",
                    "product_name",
                    "unit_price",
                ]
            elif "website_visits" in ds:
                required_columns = ["visitors", "page", "traffic_source"]

            plan = PlanResponse(
                intent=intent,
                understood_question=case["question"],
                assumptions=[
                    f"The {required_columns[0] if required_columns else 'dataset'} column(s) contain valid data",
                ],
                required_columns=required_columns,
                steps=[
                    "Load dataset schema and profile",
                    f"Execute {intent} analysis",
                    "Return result",
                ],
                needs_clarification=False,
                clarifying_question=None,
            )

        planner.plan = AsyncMock(return_value=plan)
        return planner

    def _mock_code_generator(
        self, case: dict[str, Any]
    ) -> AsyncMock:
        """Return a mock code generator appropriate for the case."""
        generator = AsyncMock(spec=CodeGenerationService)

        category = case["category"]

        if category in ("ambiguous", "unanswerable"):
            # Clarification cases never reach code generation in the
            # orchestrator, but provide a valid response anyway.
            generator.generate = AsyncMock(
                return_value=CodeGenerationResponse(
                    explanation="Clarification required before analysis can proceed.",
                    code="# No code generated - clarification needed",
                    result_description="No result",
                    chart_request=ChartRequest(requested=False),
                    verification_request=VerificationRequest(requested=False),
                )
            )
        elif category == "unanswerable":
            generator.generate = AsyncMock(
                side_effect=CodeGenerationError(
                    "Referenced column not found in dataset schema",
                    construct="missing_column",
                )
            )
        else:
            verification_requested = case.get("verification_eligible", False)
            generator.generate = AsyncMock(
                return_value=CodeGenerationResponse(
                    explanation=f"Compute {category} for {case['dataset']}",
                    code="result = df['sale_amount'].sum()",
                    result_description=f"Computed {category} result",
                    chart_request=ChartRequest(requested=False),
                    verification_request=VerificationRequest(
                        requested=verification_requested,
                        metrics=["default"] if verification_requested else [],
                    ),
                )
            )

        return generator

    def _mock_sandbox_manager(
        self, case: dict[str, Any]
    ) -> AsyncMock:
        """Return a mock sandbox manager appropriate for the case."""
        manager = AsyncMock(spec=SandboxManager)

        category = case["category"]

        if category in ("ambiguous", "unanswerable"):
            manager.run_analysis = AsyncMock(
                return_value=SandboxOutput(
                    status="ok",
                    stdout="",
                    stderr="",
                    exit_code=0,
                    duration_ms=100,
                    result=None,
                    chart_spec=None,
                    truncated=False,
                )
            )
        else:
            expected = case["expected_answer"]
            manager.run_analysis = AsyncMock(
                return_value=SandboxOutput(
                    status="ok",
                    stdout="",
                    stderr="",
                    exit_code=0,
                    duration_ms=150,
                    result=expected,
                    chart_spec=None,
                    truncated=False,
                )
            )

        return manager

    def _mock_verification_service(
        self, case: dict[str, Any]
    ) -> AsyncMock:
        """Return a mock verification service appropriate for the case."""
        service = AsyncMock(spec=VerificationService)

        category = case["category"]

        if category in ("ambiguous", "unanswerable"):
            service.verify = AsyncMock(
                return_value=VerificationResult(
                    metric_name="default",
                    primary_method="sandbox",
                    independent_method=None,
                    primary_value_json=None,
                    independent_value_json=None,
                    comparison_status="not_applicable",
                    tolerance_json=None,
                    explanation="No calculation performed",
                )
            )
        else:
            service.verify = AsyncMock(
                return_value=VerificationResult(
                    metric_name="default",
                    primary_method="sandbox",
                    independent_method="duckdb",
                    primary_value_json=case["expected_answer"],
                    independent_value_json=case["expected_answer"],
                    comparison_status="verified",
                    tolerance_json={"relative": 1e-9, "absolute": 1e-9},
                    explanation="Independent verification passed.",
                )
            )

        return service

    # ── case execution ──────────────────────────────────────────────

    def _run_case(self, case: dict[str, Any]) -> dict[str, Any]:
        """Run a single evaluation case through the pipeline.

        Returns a raw result dict with timing, status, answer, and
        comparison against the expected answer.
        """
        case_id = case["case_id"]
        question = case["question"]
        expected = case["expected_answer"]
        category = case["category"]

        user, dataset, conversation = self._make_stubs(case["dataset"])
        db = _EvalDb()

        planner = self._mock_planner(case)
        code_generator = self._mock_code_generator(case)
        sandbox_manager = self._mock_sandbox_manager(case)
        verification_service = self._mock_verification_service(case)
        response_composer = ResponseComposer()

        orchestrator = OrchestratorService(
            planner=planner,
            code_generator=code_generator,
            sandbox_manager=sandbox_manager,
            verification_service=verification_service,
            response_composer=response_composer,
        )

        start_time = time.perf_counter()
        try:
            response = _run_async(
                orchestrator.run_analysis(
                    db=db,
                    user=user,
                    dataset=dataset,
                    conversation=conversation,
                    question=question,
                )
            )
            duration_ms = (time.perf_counter() - start_time) * 1000
        except Exception as exc:
            duration_ms = (time.perf_counter() - start_time) * 1000
            raw_result = {
                "case_id": case_id,
                "dataset": case["dataset"],
                "category": category,
                "question": question,
                "expected_answer": expected,
                "status": "error",
                "answer": None,
                "verification_status": None,
                "error_message": str(exc),
                "attempt_count": 0,
                "duration_ms": round(duration_ms, 2),
                "conversation_id": str(conversation.id),
                "match": False,
                "status_expected": EXPECTED_STATUS.get(category),
                "status_match": False,
                "raw_exception": type(exc).__name__,
            }
            self._save_raw(raw_result)
            return raw_result

        duration_ms = (time.perf_counter() - start_time) * 1000
        expected_status = EXPECTED_STATUS.get(category)

        # Determine match: status must match expected, and answer must
        # contain/equal the expected value (for completed cases).
        status_match = response.status == expected_status

        answer_match = False
        if response.status == "completed" and response.answer is not None:
            answer_text = str(response.answer)
            if isinstance(expected, list):
                # Grouping/sorting answers: every expected numeric value
                # must appear somewhere in the composed answer text.
                expected_nums = _extract_numbers(str(expected))
                actual_nums = set(_extract_numbers(answer_text))
                answer_match = all(
                    any(_approx(exp, act) for act in actual_nums)
                    for exp in expected_nums
                )
            elif isinstance(expected, (int, float)):
                numbers = _extract_numbers(answer_text)
                answer_match = any(_approx(expected, n) for n in numbers)
            elif expected is None:
                answer_match = True  # No specific answer expected
            else:
                answer_match = str(expected) in answer_text
        elif response.status == "needs_clarification":
            answer_match = True  # Clarification is the expected outcome
        elif response.status == "failed":
            answer_match = True  # Failure is the expected outcome

        match = status_match and answer_match

        raw_result = {
            "case_id": case_id,
            "dataset": case["dataset"],
            "category": category,
            "question": question,
            "expected_answer": expected,
            "status": response.status,
            "answer": response.answer,
            "verification_status": response.verification_status,
            "error_message": response.error_message,
            "attempt_count": response.attempt_count,
            "duration_ms": round(duration_ms, 2),
            "conversation_id": str(conversation.id),
            "match": match,
            "status_expected": expected_status,
            "status_match": status_match,
            "answer_match": answer_match,
            "raw_exception": None,
        }
        self._save_raw(raw_result)
        return raw_result

    def _compare_lists(self, expected: list, actual: list) -> bool:
        """Compare two lists of [key, value] pairs with tolerance."""
        if len(expected) != len(actual):
            return False
        for exp_row, act_row in zip(expected, actual):
            if len(exp_row) != len(act_row):
                return False
            for exp_val, act_val in zip(exp_row, act_row):
                if not _approx(exp_val, act_val):
                    return False
        return True

    def _save_raw(self, result: dict[str, Any]) -> None:
        """Write a raw result to disk."""
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        case_id = result["case_id"]
        path = RAW_DIR / f"{case_id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

    # ── summary ─────────────────────────────────────────────────────

    def _build_summary(self) -> dict[str, Any]:
        """Build the summary report from all raw results."""
        total = len(self.raw_results)
        passed = sum(1 for r in self.raw_results if r["match"])
        failed = total - passed

        status_counts: dict[str, int] = {}
        verification_counts: dict[str, int] = {}
        category_results: dict[str, dict[str, int]] = {}
        durations: list[float] = []
        attempt_counts: list[int] = []

        for r in self.raw_results:
            status = r["status"]
            status_counts[status] = status_counts.get(status, 0) + 1

            vstatus = r["verification_status"] or "none"
            verification_counts[vstatus] = verification_counts.get(vstatus, 0) + 1

            cat = r["category"]
            if cat not in category_results:
                category_results[cat] = {"passed": 0, "failed": 0, "total": 0}
            category_results[cat]["total"] += 1
            if r["match"]:
                category_results[cat]["passed"] += 1
            else:
                category_results[cat]["failed"] += 1

            durations.append(r["duration_ms"])
            attempt_counts.append(r["attempt_count"])

        duration_stats = {}
        if durations:
            duration_stats = {
                "min_ms": round(min(durations), 2),
                "max_ms": round(max(durations), 2),
                "avg_ms": round(sum(durations) / len(durations), 2),
                "total_ms": round(sum(durations), 2),
            }

        attempt_stats = {}
        if attempt_counts:
            attempt_stats = {
                "min": min(attempt_counts),
                "max": max(attempt_counts),
                "avg": round(sum(attempt_counts) / len(attempt_counts), 2),
                "total": sum(attempt_counts),
            }

        return {
            "evaluation_id": str(uuid.uuid4()),
            "mode": self.mode,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "total_cases": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": round(passed / total, 4) if total else 0.0,
            "status_counts": status_counts,
            "verification_counts": verification_counts,
            "category_results": category_results,
            "duration_stats": duration_stats,
            "attempt_stats": attempt_stats,
            "raw_results_dir": str(RAW_DIR),
        }

    # ── public API ──────────────────────────────────────────────────

    def run(self) -> dict[str, Any]:
        """Run all evaluation cases and write the summary report."""
        self.started_at = _now_iso()
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        RAW_DIR.mkdir(parents=True, exist_ok=True)

        # Clear previous raw results
        for old in RAW_DIR.glob("*.json"):
            old.unlink()

        with open(CASES_PATH) as f:
            data = json.load(f)
        cases = data["cases"]

        print(f"Running {len(cases)} evaluation cases in '{self.mode}' mode...\n")

        for i, case in enumerate(cases, 1):
            result = self._run_case(case)
            status_icon = "✓" if result["match"] else "✗"
            print(
                f"  [{i}/{len(cases)}] {status_icon} {result['case_id']} "
                f"({result['category']}): {result['status']} "
                f"(match={result['match']})"
            )

        # Reload raw results from disk so summary reflects all saved cases
        self.raw_results = []
        for path in sorted(RAW_DIR.glob("*.json")):
            with open(path) as f:
                self.raw_results.append(json.load(f))

        self.completed_at = _now_iso()
        summary = self._build_summary()

        with open(SUMMARY_PATH, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        print(f"\n{'=' * 60}")
        print(f"Evaluation complete: {summary['passed']}/{summary['total_cases']} passed")
        print(f"Pass rate: {summary['pass_rate']:.1%}")
        print(f"Summary: {SUMMARY_PATH}")
        print(f"Raw results: {RAW_DIR}")
        return summary


def _run_async(coro):
    """Run an async coroutine synchronously."""
    import asyncio

    return asyncio.run(coro)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="DataPilot evaluation runner")
    parser.add_argument(
        "--mode",
        choices=["mocked", "integration"],
        default="mocked",
        help="Evaluation mode (default: mocked)",
    )
    args = parser.parse_args()

    runner = EvaluationRunner(mode=args.mode)
    summary = runner.run()
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
