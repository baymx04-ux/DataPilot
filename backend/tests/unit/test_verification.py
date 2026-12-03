"""Unit tests for the DuckDB verification service.

These tests exercise independent metric verification using DuckDB SQL,
comparing against primary values computed by sandbox-generated code.
"""

from __future__ import annotations

import csv
import os
from pathlib import Path

import duckdb
import pytest

from app.services.verification.service import VerificationResult, VerificationService


def _write_csv(tmp_path: Path, filename: str, rows: list[list[str]], header: list[str]) -> str:
    path = tmp_path / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    return filename


@pytest.fixture
def svc(tmp_path: Path) -> VerificationService:
    return VerificationService(upload_dir=str(tmp_path))


@pytest.mark.asyncio
async def test_verify_sum_exact_match(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["10"], ["20"], ["30"]],
        ["amount"],
    )
    result = await svc.verify(
        metric_name="sum_amount",
        primary_value=60,
        storage_key=csv_path,
    )
    assert result.comparison_status == "verified"
    assert result.independent_value_json == 60
    assert result.primary_value_json == 60


@pytest.mark.asyncio
async def test_verify_count_exact_match(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["a"], ["b"], ["c"]],
        ["name"],
    )
    result = await svc.verify(
        metric_name="count",
        primary_value=3,
        storage_key=csv_path,
    )
    assert result.comparison_status == "verified"
    assert result.independent_value_json == 3


@pytest.mark.asyncio
async def test_verify_mean_within_tolerance(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["10"], ["20"], ["30"]],
        ["amount"],
    )
    result = await svc.verify(
        metric_name="mean_amount",
        primary_value=20.0,
        storage_key=csv_path,
    )
    assert result.comparison_status == "verified"


@pytest.mark.asyncio
async def test_verify_min_max(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["5"], ["15"], ["25"]],
        ["amount"],
    )
    min_result = await svc.verify(
        metric_name="min_amount",
        primary_value=5,
        storage_key=csv_path,
    )
    assert min_result.comparison_status == "verified"

    max_result = await svc.verify(
        metric_name="max_amount",
        primary_value=25,
        storage_key=csv_path,
    )
    assert max_result.comparison_status == "verified"


@pytest.mark.asyncio
async def test_verify_mismatch(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["10"], ["20"], ["30"]],
        ["amount"],
    )
    result = await svc.verify(
        metric_name="sum_amount",
        primary_value=999,
        storage_key=csv_path,
    )
    assert result.comparison_status == "mismatch"
    assert result.independent_value_json == 60
    assert result.primary_value_json == 999


@pytest.mark.asyncio
async def test_verify_unsupported_metric(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["10"], ["20"]],
        ["amount"],
    )
    result = await svc.verify(
        metric_name="stddev_amount",
        primary_value=5,
        storage_key=csv_path,
    )
    assert result.comparison_status == "not_applicable"


@pytest.mark.asyncio
async def test_verify_null_count(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["1", ""], ["2", "b"], ["3", ""]],
        ["id", "name"],
    )
    result = await svc.verify(
        metric_name="null_count_name",
        primary_value=2,
        storage_key=csv_path,
    )
    assert result.comparison_status == "verified"
    assert result.independent_value_json == 2


@pytest.mark.asyncio
async def test_verify_duplicate_rows(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["1", "a"], ["1", "a"], ["2", "b"], ["3", "c"]],
        ["id", "name"],
    )
    result = await svc.verify(
        metric_name="duplicate_rows",
        primary_value=1,
        storage_key=csv_path,
    )
    assert result.comparison_status == "verified"


@pytest.mark.asyncio
async def test_verify_dataset_file_not_found(svc: VerificationService) -> None:
    result = await svc.verify(
        metric_name="sum_amount",
        primary_value=10,
        storage_key="nonexistent.csv",
    )
    assert result.comparison_status == "verification_error"
    assert "not found" in (result.explanation or "").lower()


@pytest.mark.asyncio
async def test_verify_no_storage_key(svc: VerificationService) -> None:
    result = await svc.verify(
        metric_name="sum_amount",
        primary_value=10,
    )
    assert result.comparison_status == "not_applicable"


@pytest.mark.asyncio
async def test_verify_tolerance_mismatch(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["10"], ["20"], ["30"]],
        ["amount"],
    )
    result = await svc.verify(
        metric_name="sum_amount",
        primary_value=65,
        storage_key=csv_path,
        tolerance={"relative": 0.01, "absolute": 0.01},
    )
    assert result.comparison_status == "mismatch"


@pytest.mark.asyncio
async def test_verify_tolerance_match(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["10"], ["20"], ["30"]],
        ["amount"],
    )
    result = await svc.verify(
        metric_name="mean_amount",
        primary_value=20.001,
        storage_key=csv_path,
        tolerance={"relative": 0.01, "absolute": 0.01},
    )
    assert result.comparison_status == "verified"


@pytest.mark.asyncio
async def test_verify_count_column(svc: VerificationService, tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path, "data.csv",
        [["1"], ["2"], ["3"], ["4"], ["5"]],
        ["id"],
    )
    result = await svc.verify(
        metric_name="count_id",
        primary_value=5,
        storage_key=csv_path,
    )
    assert result.comparison_status == "verified"


@pytest.mark.asyncio
async def test_serialization_none_value(svc: VerificationService) -> None:
    result = VerificationResult(
        metric_name="test_metric",
        primary_method="sandbox",
        independent_method="duckdb",
        primary_value_json=None,
        independent_value_json=None,
        comparison_status="not_applicable",
        tolerance_json=None,
        explanation=None,
    )
    assert result.primary_value_json is None
    assert result.independent_value_json is None
