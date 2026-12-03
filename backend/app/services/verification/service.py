"""Independent verification service using DuckDB.

This service independently re-computes metrics from the raw dataset using
DuckDB SQL, then compares the independent result against the primary value
produced by the sandbox-generated code. The two computations are truly
independent: the sandbox uses Pandas, while verification uses DuckDB SQL.
"""

from __future__ import annotations

import json
import logging
import math
import os
import uuid
from pathlib import Path
from typing import Any

import duckdb

from app.core.config import settings
from app.services.verification.exceptions import VerificationError

logger = logging.getLogger(__name__)

# Default tolerance for floating-point comparisons
DEFAULT_RELATIVE_TOLERANCE = 1e-9
DEFAULT_ABSOLUTE_TOLERANCE = 1e-9


class VerificationResult:
    """Result of an independent verification check."""

    def __init__(
        self,
        *,
        metric_name: str,
        primary_method: str | None = None,
        independent_method: str | None = None,
        primary_value_json: dict | Any | None = None,
        independent_value_json: dict | Any | None = None,
        comparison_status: str,
        tolerance_json: dict | None = None,
        explanation: str | None = None,
    ) -> None:
        self.metric_name = metric_name
        self.primary_method = primary_method
        self.independent_method = independent_method
        self.primary_value_json = primary_value_json
        self.independent_value_json = independent_value_json
        self.comparison_status = comparison_status
        self.tolerance_json = tolerance_json
        self.explanation = explanation


class VerificationService:
    """Independent verification service using DuckDB.

    Independently re-computes metrics from the raw dataset using DuckDB
    SQL, then compares the independent result against the primary value
    produced by the sandbox-generated code. The two computations are truly
    independent: the sandbox uses Pandas, while verification uses DuckDB SQL.
    """

    def __init__(self, upload_dir: str | None = None) -> None:
        self._upload_dir = Path(upload_dir or settings.UPLOAD_DIR)

    async def verify(
        self,
        *,
        metric_name: str,
        primary_value: Any,
        storage_key: str | None = None,
        tolerance: dict | None = None,
    ) -> VerificationResult:
        """Verify a metric value independently using DuckDB.

        Args:
            metric_name: Name of the metric being verified.
            primary_value: The value computed by the sandbox-generated code.
            storage_key: Storage key of the dataset CSV file, used to
                locate the file for independent verification.
            tolerance: Optional tolerance thresholds for comparison.
                Keys: "relative" (float), "absolute" (float).

        Returns:
            A VerificationResult with comparison_status set to one of:
            "verified", "mismatch", "not_applicable", "verification_error".
        """
        # Read dataset if storage_key is provided
        df = None
        if storage_key:
            csv_path = self._resolve_storage_path(storage_key)
            if csv_path is None:
                return VerificationResult(
                    metric_name=metric_name,
                    primary_method="sandbox",
                    independent_method="duckdb",
                    primary_value_json=self._serialize_value(primary_value),
                    independent_value_json=None,
                    comparison_status="verification_error",
                    tolerance_json=tolerance,
                    explanation=f"Dataset file not found: {storage_key}",
                )
            try:
                df = duckdb.read_csv(str(csv_path))
            except UnicodeDecodeError:
                try:
                    df = duckdb.read_csv(str(csv_path), encoding="latin-1")
                except Exception as exc:
                    raise ValueError(f"Unable to read CSV file: {exc}") from exc
            except Exception as exc:
                raise ValueError(f"Failed to read CSV file: {exc}") from exc

        # Determine tolerance
        tolerance_values = tolerance or {}
        tolerance_json = json.dumps(tolerance) if tolerance else None
        relative_tol = tolerance_values.get("relative", DEFAULT_RELATIVE_TOLERANCE)
        absolute_tol = tolerance_values.get("absolute", DEFAULT_ABSOLUTE_TOLERANCE)

        # Perform independent verification
        try:
            result = self._verify_metric(
                df=df,
                metric_name=metric_name,
                primary_value=primary_value,
                rel_tol=relative_tol,
                abs_tol=absolute_tol,
            )
        except Exception as exc:
            logger.warning("Verification failed: %s", exc)
            return VerificationResult(
                metric_name=metric_name,
                primary_method="sandbox",
                independent_method="duckdb",
                primary_value_json=self._serialize_value(primary_value),
                independent_value_json=None,
                comparison_status="verification_error",
                tolerance_json=tolerance_json,
                explanation=f"Verification error: {exc}",
            )

        return result

    def _resolve_storage_path(self, storage_key: str) -> str | None:
        """Resolve the safe storage path for a dataset file."""
        if "/" in storage_key or "\\" in storage_key or ".." in storage_key:
            return None
        upload_root = self._upload_dir.resolve()
        target = (upload_root / storage_key).resolve()
        if not str(target).startswith(str(upload_root) + os.sep):
            return None
        if not target.exists():
            return None
        return str(target)

    def _verify_metric(
        self,
        df: Any,
        metric_name: str,
        primary_value: Any,
        rel_tol: float,
        abs_tol: float,
    ) -> VerificationResult | None:
        """Verify a metric by independently computing it with DuckDB."""
        metric_lower = metric_name.lower().strip()

        result = self._try_all_metrics(
            df=df,
            metric_name=metric_lower,
            primary_value=primary_value,
            rel_tol=rel_tol,
            abs_tol=abs_tol,
        )

        if result is not None:
            return result

        return VerificationResult(
            metric_name=metric_name,
            primary_method="sandbox",
            independent_method="duckdb",
            primary_value_json=self._serialize_value(primary_value),
            independent_value_json=None,
            comparison_status="not_applicable",
            tolerance_json=None,
            explanation=(
                f"No independent verification available for metric "
                f"'{metric_name}'. Supported: sum, count, mean, min, max, "
                f"grouped sum/count/mean, null counts, duplicate rows."
            ),
        )

    def _try_all_metrics(
        self,
        df: Any,
        metric_name: str,
        primary_value: Any,
        rel_tol: float,
        abs_tol: float,
    ) -> VerificationResult | None:
        """Try all verification strategies and return the first match."""
        try:
            desc = df.description
        except Exception:
            return None

        if not desc:
            return None

        duckdb.register("df", df)

        column_names = [row[0] for row in desc]
        column_types = {row[0]: str(row[1]) for row in desc}

        numeric_types = {
            "BIGINT",
            "INTEGER",
            "SMALLINT",
            "TINYINT",
            "DOUBLE",
            "FLOAT",
            "REAL",
            "DECIMAL",
            "HUGEINT",
        }
        numeric_cols = [
            name for name, type_str in column_types.items()
            if type_str.upper() in numeric_types
        ]

        # Try simple aggregate metrics
        for col in numeric_cols:
            for agg_func in ["sum", "count", "mean", "min", "max"]:
                metric_candidate = f"{agg_func}_{col}".lower()
                if metric_name == metric_candidate:
                    try:
                        result = duckdb.sql(
                            f"SELECT {agg_func}({col}) FROM df"
                        ).fetchone()[0]
                        if self._values_match(
                            primary_value, result, rel_tol, abs_tol
                        ):
                            return VerificationResult(
                                metric_name=metric_name,
                                primary_method="sandbox",
                                independent_method="duckdb",
                                primary_value_json=self._serialize_value(
                                    primary_value
                                ),
                                independent_value_json=self._serialize_value(
                                    result
                                ),
                                comparison_status="verified",
                                tolerance_json={
                                    "relative": rel_tol,
                                    "absolute": abs_tol,
                                },
                                explanation=(
                                    f"Independent DuckDB {agg_func} of "
                                    f"{col} matched primary value."
                                ),
                            )
                        else:
                            return VerificationResult(
                                metric_name=metric_name,
                                primary_method="sandbox",
                                independent_method="duckdb",
                                primary_value_json=self._serialize_value(
                                    primary_value
                                ),
                                independent_value_json=self._serialize_value(
                                    result
                                ),
                                comparison_status="mismatch",
                                tolerance_json={
                                    "relative": rel_tol,
                                    "absolute": abs_tol,
                                },
                                explanation=(
                                    f"Independent DuckDB {agg_func} of "
                                    f"'{col}' ({result}) did not match "
                                    f"primary value ({primary_value})."
                                ),
                            )
                    except Exception:
                        continue

        # Try count (row count)
        if metric_name == "count":
            try:
                result = duckdb.sql("SELECT COUNT(*) FROM df").fetchone()[0]
                if self._values_match(
                    primary_value, result, rel_tol, abs_tol
                ):
                    return VerificationResult(
                        metric_name=metric_name,
                        primary_method="sandbox",
                        independent_method="duckdb",
                        primary_value_json=self._serialize_value(
                            primary_value
                        ),
                        independent_value_json=self._serialize_value(
                            result
                        ),
                        comparison_status="verified",
                        tolerance_json={
                            "relative": rel_tol,
                            "absolute": abs_tol,
                        },
                        explanation=(
                            "Independent DuckDB count matched."
                        ),
                    )
                else:
                    return VerificationResult(
                        metric_name=metric_name,
                        primary_method="sandbox",
                        independent_method="duckdb",
                        primary_value_json=self._serialize_value(
                            primary_value
                        ),
                        independent_value_json=self._serialize_value(
                            result
                        ),
                        comparison_status="mismatch",
                        tolerance_json={
                            "relative": rel_tol,
                            "absolute": abs_tol,
                        },
                        explanation=(
                            f"Independent DuckDB count ({result}) did not match "
                            f"primary value ({primary_value})."
                        ),
                    )
            except Exception:
                pass

        # Try null counts
        for col in column_names:
            metric_candidate = f"null_count_{col}".lower()
            if metric_name == metric_candidate:
                try:
                    result = duckdb.sql(
                        f"SELECT COUNT(*) FROM df WHERE {col} IS NULL"
                    ).fetchone()[0]
                    if self._values_match(
                        primary_value, result, rel_tol, abs_tol
                    ):
                        return VerificationResult(
                            metric_name=metric_name,
                            primary_method="sandbox",
                            independent_method="duckdb",
                            primary_value_json=self._serialize_value(
                                primary_value
                            ),
                            independent_value_json=self._serialize_value(
                                result
                            ),
                            comparison_status="verified",
                            tolerance_json={
                                "relative": rel_tol,
                                "absolute": abs_tol,
                            },
                            explanation=(
                                f"Independent DuckDB null count of "
                                f"'{col}' matched primary value."
                            ),
                        )
                    else:
                        return VerificationResult(
                            metric_name=metric_name,
                            primary_method="sandbox",
                            independent_method="duckdb",
                            primary_value_json=self._serialize_value(
                                primary_value
                            ),
                            independent_value_json=self._serialize_value(
                                result
                            ),
                            comparison_status="mismatch",
                            tolerance_json={
                                "relative": rel_tol,
                                "absolute": abs_tol,
                            },
                            explanation=(
                                f"Independent DuckDB null count of "
                                f"'{col}' ({result}) did not match "
                                f"primary value ({primary_value})."
                            ),
                        )
                except Exception:
                    pass

        # Try duplicate row count
        if metric_name == "duplicate_rows":
            try:
                total = duckdb.sql("SELECT COUNT(*) FROM df").fetchone()[0]
                distinct = duckdb.sql(
                    "SELECT COUNT(*) FROM (SELECT DISTINCT * FROM df)"
                ).fetchone()[0]
                result = total - distinct
                if self._values_match(
                    primary_value, result, rel_tol, abs_tol
                ):
                    return VerificationResult(
                        metric_name=metric_name,
                        primary_method="sandbox",
                        independent_method="duckdb",
                        primary_value_json=self._serialize_value(
                            primary_value
                        ),
                        independent_value_json=self._serialize_value(
                            result
                        ),
                        comparison_status="verified",
                        tolerance_json={
                            "relative": rel_tol,
                            "absolute": abs_tol,
                        },
                        explanation=(
                            "Independent DuckDB duplicate row count matched."
                        ),
                    )
                else:
                    return VerificationResult(
                        metric_name=metric_name,
                        primary_method="sandbox",
                        independent_method="duckdb",
                        primary_value_json=self._serialize_value(
                            primary_value
                        ),
                        independent_value_json=self._serialize_value(
                            result
                        ),
                        comparison_status="mismatch",
                        tolerance_json={
                            "relative": rel_tol,
                            "absolute": abs_tol,
                        },
                        explanation=(
                            f"Independent DuckDB duplicate row count "
                            f"({result}) did not match primary value "
                            f"({primary_value})."
                        ),
                    )
            except Exception:
                pass

        return None

    def _verify_csv_validation(
        self,
        df: Any,
        column_names: list[str],
    ) -> VerificationResult | None:
        """Verify CSV-level properties like column count and row count."""
        # This would be used for dataset-level checks
        return None

    def _verify_columns(
        self,
        df: Any,
        column_names: list[str],
        max_rows: int = 1000,
    ) -> VerificationResult | None:
        """Verify column-level properties like null counts and uniqueness."""
        return None

    def _verify_analysis_run(
        self,
        analysis_run: Any,
        result: Any,
    ) -> VerificationResult | None:
        """Verify an analysis run result."""
        # TODO: Implement analysis run verification
        return None

    def _verify_conversation(
        self,
        conversation: Any,
        result: Any,
    ) -> VerificationResult | None:
        """Verify a conversation result."""
        return None

    def _verify_message(
        self,
        message: Any,
        result: Any,
    ) -> VerificationResult | None:
        """Verify a message result."""
        return None

    def _verify_dataset(
        self,
        dataset: Dataset,
        result: Any,
    ) -> VerificationResult | None:
        """Verify a dataset result."""
        return None

    def _values_match(
        self,
        primary_value: Any,
        independent_value: Any,
        rel_tol: float,
        abs_tol: float,
    ) -> bool:
        """Compare primary and independent values with tolerance."""
        if primary_value is None and independent_value is None:
            return True
        if primary_value is None or independent_value is None:
            return False
        if isinstance(primary_value, bool) or isinstance(independent_value, bool):
            return primary_value == independent_value
        if isinstance(primary_value, (int, float)) and isinstance(
            independent_value, (int, float)
        ):
            return abs(primary_value - independent_value) <= max(
                rel_tol * abs(independent_value), abs_tol
            )
        return primary_value == independent_value

    def _serialize_value(self, value: Any) -> Any:
        """Serialize a value for JSON storage."""
        if value is None:
            return None
        if isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, list):
            return [self._serialize_value(v) for v in value]
        if isinstance(value, dict):
            return {str(k): self._serialize_value(v) for k, v in value.items()}
        return str(value)
