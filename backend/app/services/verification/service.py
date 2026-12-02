"""Independent verification service.

This is a minimal interface that will be fully implemented in Prompt 25.
For now, it returns not_applicable for all metrics since the actual
DuckDB-based independent verification logic is not yet implemented.

The orchestrator calls this service when
code_response.verification_request.requested is True.
"""

from __future__ import annotations

from typing import Any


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
    """Independent verification service for analysis results.

    Currently a stub - Prompt 25 will implement the actual DuckDB-based
    verification that independently re-computes metrics from the raw
    dataset and compares them against the sandbox-generated result.
    """

    async def verify(
        self,
        *,
        metric_name: str,
        primary_value: Any,
        independent_value: Any = None,
        tolerance: dict | None = None,
    ) -> VerificationResult:
        """Verify a metric value independently.

        Args:
            metric_name: Name of the metric being verified.
            primary_value: The value computed by the sandbox-generated code.
            independent_value: The value from an independent method (not yet
                implemented - Prompt 25).
            tolerance: Optional tolerance thresholds for comparison.

        Returns:
            A VerificationResult with comparison_status set to
            "not_applicable" since actual verification is not yet
            implemented.
        """
        return VerificationResult(
            metric_name=metric_name,
            primary_method="sandbox",
            independent_method=None,
            primary_value_json=primary_value
            if isinstance(primary_value, dict)
            else {"value": primary_value},
            independent_value_json=None,
            comparison_status="not_applicable",
            tolerance_json=tolerance,
            explanation=(
                "Verification not yet implemented - Prompt 25 will implement "
                "independent DuckDB verification against the raw dataset."
            ),
        )
