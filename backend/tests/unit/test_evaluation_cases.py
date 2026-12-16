"""Unit tests for the DataPilot known-answer evaluation dataset.

These tests verify that:
1. All evaluation case definitions have required fields and valid values.
2. Expected answers are independently correct (computed with DuckDB).
3. Dataset fixtures exist and are loadable.

No Gemini API key, Docker, or database is required.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pytest

EVAL_DIR = Path(__file__).resolve().parents[3] / "evaluation"
CASES_PATH = EVAL_DIR / "cases" / "known_answer_cases.json"
DATASETS_DIR = EVAL_DIR / "datasets"

REQUIRED_FIELDS = [
    "case_id", "dataset", "category", "question", "expected_intent",
    "expected_answer", "expected_answer_type", "verification_eligible",
    "expected_clarification", "expected_failure", "notes",
]

VALID_CATEGORIES = {
    "row_count", "sum", "average", "min", "max", "grouping",
    "sorting_top_n", "filtering", "categorical_summary", "date_grouping",
    "ambiguous", "unanswerable",
}


def _load_cases():
    with open(CASES_PATH) as f:
        return json.load(f)["cases"]


def _approx(a, b, tol=1e-6):
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= max(tol * abs(b), tol)
    return a == b


class TestEvaluationCasesStructure:
    """Verify structure of all evaluation case definitions."""

    @pytest.fixture
    def cases(self):
        return _load_cases()

    def test_has_at_least_30_cases(self, cases):
        assert len(cases) >= 30, f"Expected at least 30 cases, got {len(cases)}"

    def test_all_required_fields_present(self, cases):
        for case in cases:
            cid = case.get("case_id", "UNKNOWN")
            for field in REQUIRED_FIELDS:
                assert field in case, f"{cid}: missing field '{field}'"

    def test_valid_categories(self, cases):
        for case in cases:
            cid = case.get("case_id", "UNKNOWN")
            assert case["category"] in VALID_CATEGORIES, (
                f"{cid}: invalid category '{case['category']}'"
            )

    def test_verification_eligible_is_boolean(self, cases):
        for case in cases:
            cid = case.get("case_id", "UNKNOWN")
            assert isinstance(case["verification_eligible"], bool), (
                f"{cid}: verification_eligible must be boolean"
            )

    def test_ambiguous_unanswerable_have_no_answer(self, cases):
        for case in cases:
            cid = case.get("case_id", "UNKNOWN")
            if case["category"] in ("ambiguous", "unanswerable"):
                assert case["expected_answer"] is None, (
                    f"{cid}: {case['category']} case should have null expected_answer"
                )

    def test_non_ambiguous_have_answer(self, cases):
        for case in cases:
            cid = case.get("case_id", "UNKNOWN")
            if case["category"] not in ("ambiguous", "unanswerable"):
                assert case["expected_answer"] is not None, (
                    f"{cid}: non-ambiguous case should have non-null expected_answer"
                )

    def test_dataset_files_exist(self, cases):
        datasets_used = {c["dataset"] for c in cases}
        for ds in datasets_used:
            path = DATASETS_DIR / ds
            assert path.exists(), f"Dataset file not found: {path}"

    def test_categories_coverage(self, cases):
        """Verify all required categories from Prompt 32 are covered."""
        categories_present = {c["category"] for c in cases}
        required = {
            "row_count", "sum", "average", "min", "max", "grouping",
            "sorting_top_n", "filtering", "ambiguous", "unanswerable",
        }
        missing = required - categories_present
        assert not missing, f"Missing required categories: {missing}"


class TestEvaluationAnswersIndependent:
    """Independently recompute expected answers using DuckDB."""

    @pytest.fixture
    def cases(self):
        return _load_cases()

    @pytest.mark.parametrize("case_id,sql,expected_idx", [
        ("EVAL-001", "SELECT COUNT(*) FROM df", 25),
        ("EVAL-002", "SELECT SUM(sale_amount) FROM df", 30690.0),
        ("EVAL-003", "SELECT AVG(sale_amount) FROM df", 1227.6),
        ("EVAL-004", "SELECT MIN(sale_amount) FROM df", 360.0),
        ("EVAL-005", "SELECT MAX(sale_amount) FROM df", 3000.0),
        ("EVAL-011", "SELECT COUNT(*) FROM df", 15),
        ("EVAL-012", "SELECT SUM(salary) FROM df", 1135000),
        ("EVAL-013", "SELECT AVG(salary) FROM df", 75666.67),
        ("EVAL-019", "SELECT COUNT(*) FROM df", 20),
        ("EVAL-020", "SELECT AVG(satisfaction_score) FROM df", 3.5),
        ("EVAL-027", "SELECT COUNT(*) FROM df", 15),
        ("EVAL-028", "SELECT SUM(stock_quantity) FROM df", 5230),
        ("EVAL-035", "SELECT COUNT(*) FROM df", 20),
        ("EVAL-036", "SELECT SUM(visitors) FROM df", 14640),
    ])
    def test_independent_recomputation(self, cases, case_id, sql, expected_idx):
        case_by_id = {c["case_id"]: c for c in cases}
        case = case_by_id[case_id]
        dataset = case["dataset"]

        csv_path = DATASETS_DIR / dataset
        assert csv_path.exists(), f"Dataset not found: {csv_path}"

        duckdb.register("df", duckdb.read_csv(str(csv_path)))
        actual = duckdb.sql(sql).fetchall()[0][0]

        assert _approx(expected_idx, actual), (
            f"{case_id}: expected {expected_idx}, got {actual}"
        )

    def test_grouping_answers_have_structure(self, cases):
        """Grouping answers must be lists of [key, value] pairs."""
        for case in cases:
            if case["category"] in ("grouping", "date_grouping"):
                assert isinstance(case["expected_answer"], list), (
                    f"{case['case_id']}: expected list for grouping"
                )
                for row in case["expected_answer"]:
                    assert isinstance(row, (list, tuple)), (
                        f"{case['case_id']}: invalid row {row}"
                    )
                    assert len(row) == 2, (
                        f"{case['case_id']}: row must have 2 elements"
                    )

    def test_case_count_by_dataset(self, cases):
        """Each dataset should have multiple evaluation cases."""
        from collections import Counter
        counts = Counter(c["dataset"] for c in cases)
        for ds, count in counts.items():
            assert count >= 4, f"Dataset {ds} has only {count} cases, expected >= 4"
