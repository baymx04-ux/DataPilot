"""Unit tests for the evaluation runner (Prompt 33).

These tests verify that:
1. The evaluation runner loads all cases correctly.
2. Running in mocked mode produces a valid summary report.
3. All 45 evaluation cases pass in mocked mode.
4. Raw per-case results are saved to disk.
5. The summary report includes all required metrics.

No Gemini API key, Docker daemon, or database is required.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

# Ensure the repo root and backend package are importable
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # repo root
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # backend dir

from evaluation.evaluation_runner import EvaluationRunner  # noqa: E402

EVAL_DIR = Path(__file__).resolve().parents[3] / "evaluation"
CASES_PATH = EVAL_DIR / "cases" / "known_answer_cases.json"
RESULTS_DIR = EVAL_DIR / "results"
RAW_DIR = RESULTS_DIR / "raw"
SUMMARY_PATH = RESULTS_DIR / "summary.json"


class TestEvaluationRunner:
    """Tests for the evaluation runner."""

    @pytest.fixture
    def runner(self):
        return EvaluationRunner(mode="mocked")

    def test_cases_file_exists(self):
        assert CASES_PATH.exists(), f"Cases file not found: {CASES_PATH}"

    def test_cases_has_at_least_30(self):
        with open(CASES_PATH) as f:
            data = json.load(f)
        assert len(data["cases"]) >= 30, f"Expected >= 30 cases, got {len(data['cases'])}"

    def test_runner_produces_summary(self, runner):
        summary = runner.run()
        assert summary is not None
        assert summary["mode"] == "mocked"
        assert summary["total_cases"] == 45
        assert summary["passed"] == 45
        assert summary["failed"] == 0
        assert summary["pass_rate"] == 1.0
        assert summary["started_at"] is not None
        assert summary["completed_at"] is not None

    def test_summary_has_required_fields(self, runner):
        runner.run()
        summary = json.loads(SUMMARY_PATH.read_text())
        required_fields = [
            "evaluation_id", "mode", "started_at", "completed_at",
            "total_cases", "passed", "failed", "pass_rate",
            "status_counts", "verification_counts",
            "category_results", "duration_stats", "attempt_stats",
            "raw_results_dir",
        ]
        for field in required_fields:
            assert field in summary, f"Summary missing field: {field}"

    def test_raw_results_saved(self, runner):
        runner.run()
        raw_files = list(RAW_DIR.glob("*.json"))
        assert len(raw_files) == 45, f"Expected 45 raw result files, got {len(raw_files)}"

    def test_all_categories_covered(self, runner):
        runner.run()
        summary = json.loads(SUMMARY_PATH.read_text())
        categories = set(summary["category_results"].keys())
        required_categories = {
            "row_count", "sum", "average", "min", "max", "grouping",
            "sorting_top_n", "filtering", "categorical_summary",
            "date_grouping", "ambiguous", "unanswerable",
        }
        assert required_categories.issubset(categories), (
            f"Missing categories: {required_categories - categories}"
        )

    def test_all_categories_pass(self, runner):
        runner.run()
        summary = json.loads(SUMMARY_PATH.read_text())
        for cat, result in summary["category_results"].items():
            assert result["failed"] == 0, f"Category {cat} had {result['failed']} failures"
            assert result["passed"] == result["total"], (
                f"Category {cat}: {result['passed']}/{result['total']} passed"
            )

    def test_duration_stats_present(self, runner):
        runner.run()
        summary = json.loads(SUMMARY_PATH.read_text())
        stats = summary["duration_stats"]
        assert "min_ms" in stats
        assert "max_ms" in stats
        assert "avg_ms" in stats
        assert "total_ms" in stats

    def test_attempt_stats_present(self, runner):
        runner.run()
        summary = json.loads(SUMMARY_PATH.read_text())
        stats = summary["attempt_stats"]
        assert "min" in stats
        assert "max" in stats
        assert "avg" in stats
        assert "total" in stats

    def test_raw_result_structure(self, runner):
        runner.run()
        raw_files = sorted(RAW_DIR.glob("*.json"))
        # Check first raw result
        first = json.loads(raw_files[0].read_text())
        required_fields = [
            "case_id", "dataset", "category", "question",
            "expected_answer", "status", "answer",
            "verification_status", "error_message",
            "attempt_count", "duration_ms", "conversation_id",
            "match", "status_expected", "status_match",
            "answer_match", "raw_exception",
        ]
        for field in required_fields:
            assert field in first, f"Raw result missing field: {field}"
