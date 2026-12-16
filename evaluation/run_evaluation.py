"""Evaluation runner for DataPilot known-answer dataset.

Validates the structure of evaluation cases and independently recomputes
expected answers using DuckDB to confirm they are correct.

Usage:
    python evaluation/run_evaluation.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb

CASES_PATH = Path(__file__).resolve().parent / "cases" / "known_answer_cases.json"
DATASETS_DIR = Path(__file__).resolve().parent / "datasets"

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


def validate_structure(cases):
    """Check every case has required fields and valid values."""
    errors = []
    for case in cases:
        cid = case.get("case_id", "UNKNOWN")
        for field in REQUIRED_FIELDS:
            if field not in case:
                errors.append(f"{cid}: missing field '{field}'")
        if case.get("category") not in VALID_CATEGORIES:
            errors.append(f"{cid}: invalid category '{case.get('category')}'")
        if case.get("verification_eligible") not in (True, False):
            errors.append(f"{cid}: verification_eligible must be boolean")
        if case.get("expected_answer") is None and case["category"] not in ("ambiguous", "unanswerable"):
            errors.append(f"{cid}: non-ambiguous case has null expected_answer")
    return errors


def recompute_and_compare(cases):
    """Independently recompute a subset of answers using DuckDB."""
    results = []

    checks = [
        # (dataset, sql, expected_case_id, description)
        ("retail_sales.csv", "SELECT COUNT(*) FROM df", "EVAL-001", "row count"),
        ("retail_sales.csv", "SELECT SUM(sale_amount) FROM df", "EVAL-002", "sum sale_amount"),
        ("retail_sales.csv", "SELECT AVG(sale_amount) FROM df", "EVAL-003", "avg sale_amount"),
        ("retail_sales.csv", "SELECT MIN(sale_amount) FROM df", "EVAL-004", "min sale_amount"),
        ("retail_sales.csv", "SELECT MAX(sale_amount) FROM df", "EVAL-005", "max sale_amount"),
        ("employee_records.csv", "SELECT COUNT(*) FROM df", "EVAL-011", "employee row count"),
        ("employee_records.csv", "SELECT SUM(salary) FROM df", "EVAL-012", "sum salary"),
        ("employee_records.csv", "SELECT AVG(salary) FROM df", "EVAL-013", "avg salary"),
        ("customer_survey.csv", "SELECT COUNT(*) FROM df", "EVAL-019", "survey row count"),
        ("customer_survey.csv", "SELECT AVG(satisfaction_score) FROM df", "EVAL-020", "avg satisfaction"),
        ("product_inventory.csv", "SELECT COUNT(*) FROM df", "EVAL-027", "inventory row count"),
        ("product_inventory.csv", "SELECT SUM(stock_quantity) FROM df", "EVAL-028", "total stock"),
        ("website_visits.csv", "SELECT COUNT(*) FROM df", "EVAL-035", "visits row count"),
        ("website_visits.csv", "SELECT SUM(visitors) FROM df", "EVAL-036", "total visitors"),
    ]

    case_by_id = {c["case_id"]: c for c in cases}

    for dataset, sql, case_id, desc in checks:
        csv_path = DATASETS_DIR / dataset
        if not csv_path.exists():
            results.append((case_id, False, f"Dataset not found: {csv_path}"))
            continue

        duckdb.register("df", duckdb.read_csv(str(csv_path)))
        actual = duckdb.sql(sql).fetchall()[0][0]

        case = case_by_id.get(case_id)
        if not case:
            results.append((case_id, False, f"Case {case_id} not found"))
            continue

        expected = case["expected_answer"]
        ok = _approx(expected, actual)
        results.append((case_id, ok, f"{desc}: expected {expected}, got {actual}"))

    return results


def main():
    if not CASES_PATH.exists():
        print(f"ERROR: Cases file not found: {CASES_PATH}", file=sys.stderr)
        return 1

    with open(CASES_PATH) as f:
        data = json.load(f)

    cases = data["cases"]
    print(f"Validating {len(cases)} evaluation cases...\n")

    # 1. Structure validation
    struct_errors = validate_structure(cases)
    if struct_errors:
        print("STRUCTURE ERRORS:")
        for err in struct_errors:
            print(f"  - {err}")
        print()
    else:
        print("Structure: all cases have required fields and valid values.\n")

    # 2. Independent recomputation
    print("Independent recomputation (DuckDB):")
    recompute_results = recompute_and_compare(cases)
    recompute_passed = 0
    recompute_failed = 0
    for case_id, ok, detail in recompute_results:
        status = "PASS" if ok else "FAIL"
        print(f"  {case_id}: {status} - {detail}")
        if ok:
            recompute_passed += 1
        else:
            recompute_failed += 1

    total_errors = len(struct_errors) + recompute_failed
    print(f"\nResults: {recompute_passed} recomputed checks passed, {recompute_failed} failed, {len(struct_errors)} structure errors")
    return 0 if total_errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
