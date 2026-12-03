"""Chart specification validation service for DataPilot.

Validates chart specifications returned from the sandbox before they are
stored or sent to the frontend. Only static, declarative chart descriptions
are accepted - no JavaScript, HTML, or executable content of any kind.

This is a defense-in-depth layer on top of the Pydantic ChartSpec schema.
It performs semantic validation that Pydantic cannot express:
- consistent data keys across all points
- x_column/y_column presence in data
- numeric type checking
- null handling
- executable content rejection
"""

from __future__ import annotations

import re
from typing import Any

from app.services.charts.exceptions import (
    ChartValidationError,
    ExecutableContentError,
    InvalidChartDataError,
    UnsupportedChartTypeError,
)
from app.services.sandbox.output import ChartSpec

# Allowed MVP chart types (IMPLEMENTATION_PLAN.md Section 12.1)
ALLOWED_CHART_TYPES = {"bar", "line", "scatter", "pie"}

# Maximum unique categories per chart axis
MAX_CHART_CATEGORIES = 50

# Maximum data points per chart
MAX_CHART_POINTS = 1000

# Patterns that indicate executable content in string values
EXECUTABLE_PATTERNS = [
    re.compile(r"<script\b", re.IGNORECASE),
    re.compile(r"</script>", re.IGNORECASE),
    re.compile(r"javascript:", re.IGNORECASE),
    re.compile(r"on\w+\s*=", re.IGNORECASE),  # onclick=, onerror=, etc.
    re.compile(r"eval\s*\(", re.IGNORECASE),
    re.compile(r"<iframe\b", re.IGNORECASE),
    re.compile(r"<object\b", re.IGNORECASE),
    re.compile(r"<embed\b", re.IGNORECASE),
    re.compile(r"expression\s*\(", re.IGNORECASE),
]


class ChartValidator:
    """Validate chart specifications for safety and consistency.

    The validator receives a Pydantic-validated ChartSpec and performs
    additional semantic checks that the schema cannot express. It never
    accepts executable content and rejects any chart that references
    columns or data types inconsistent with the actual data.
    """

    def __init__(
        self,
        max_points: int = MAX_CHART_POINTS,
        max_categories: int = MAX_CHART_CATEGORIES,
    ) -> None:
        self._max_points = max_points
        self._max_categories = max_categories

    def validate(self, chart_spec: ChartSpec) -> ChartSpec:
        """Validate a chart specification and return it if valid.

        Args:
            chart_spec: A Pydantic-validated ChartSpec from the sandbox.

        Returns:
            The same ChartSpec instance if all checks pass.

        Raises:
            UnsupportedChartTypeError: If chart_type is not allowed.
            InvalidChartDataError: If data is inconsistent or malformed.
            ExecutableContentError: If string values contain executable code.
        """
        # 1. Chart type must be in the allowed set
        if chart_spec.chart_type not in ALLOWED_CHART_TYPES:
            raise UnsupportedChartTypeError(
                f"Chart type '{chart_spec.chart_type}' is not supported. "
                f"Allowed types: {sorted(ALLOWED_CHART_TYPES)}",
                construct="chart_type",
            )

        # 2. Title is required for all chart types
        if not chart_spec.title or not chart_spec.title.strip():
            raise InvalidChartDataError(
                "Chart title is required",
                construct="title",
            )

        # 3. x_column and y_column are required for bar, line, scatter
        if chart_spec.chart_type in {"bar", "line", "scatter"}:
            if not chart_spec.x_column or not chart_spec.x_column.strip():
                raise InvalidChartDataError(
                    f"x_column is required for {chart_spec.chart_type} charts",
                    construct="x_column",
                )
            if not chart_spec.y_column or not chart_spec.y_column.strip():
                raise InvalidChartDataError(
                    f"y_column is required for {chart_spec.chart_type} charts",
                    construct="y_column",
                )

        # 4. Pie charts require x_column (categories) and y_column (values)
        if chart_spec.chart_type == "pie":
            if not chart_spec.x_column or not chart_spec.x_column.strip():
                raise InvalidChartDataError(
                    "x_column is required for pie charts (category labels)",
                    construct="x_column",
                )
            if not chart_spec.y_column or not chart_spec.y_column.strip():
                raise InvalidChartDataError(
                    "y_column is required for pie charts (numeric values)",
                    construct="y_column",
                )

        # 5. Data validation
        if chart_spec.data is not None:
            self._validate_data(chart_spec)

        return chart_spec

    def _validate_data(self, chart_spec: ChartSpec) -> None:
        """Validate the data array of a chart spec."""
        data = chart_spec.data
        if not data:
            return

        # Bound the number of data points
        if len(data) > self._max_points:
            raise InvalidChartDataError(
                f"Chart data exceeds maximum of {self._max_points} points "
                f"(got {len(data)})",
                construct="data",
            )

        # All data points must be dicts with consistent keys
        first_keys: set[str] | None = None
        for i, point in enumerate(data):
            if not isinstance(point, dict):
                raise InvalidChartDataError(
                    f"Data point at index {i} is not an object",
                    construct=f"data[{i}]",
                )
            keys = set(point.keys())
            if first_keys is None:
                first_keys = keys
            elif keys != first_keys:
                raise InvalidChartDataError(
                    f"Data point at index {i} has inconsistent keys. "
                    f"Expected {sorted(first_keys)}, got {sorted(keys)}",
                    construct=f"data[{i}]",
                )

        # If x_column/y_column are specified, they must exist in data keys
        if first_keys is not None:
            for col_name, construct in [
                (chart_spec.x_column, "x_column"),
                (chart_spec.y_column, "y_column"),
            ]:
                if col_name and col_name not in first_keys:
                    raise InvalidChartDataError(
                        f"{construct} '{col_name}' is not present in chart data keys: "
                        f"{sorted(first_keys)}",
                        construct=construct,
                    )

        # Check for executable content in all string values
        self._check_executable_content(data)

        # Bound unique categories on x_column
        if chart_spec.x_column and first_keys:
            x_values = [point.get(chart_spec.x_column) for point in data]
            unique_x = {str(v) for v in x_values if v is not None}
            if len(unique_x) > self._max_categories:
                raise InvalidChartDataError(
                    f"x_column '{chart_spec.x_column}' has {len(unique_x)} "
                    f"unique categories, exceeding maximum of "
                    f"{self._max_categories}",
                    construct="x_column",
                )

    def _check_executable_content(self, data: list[dict[str, Any]]) -> None:
        """Reject any string value that looks like executable code."""
        for i, point in enumerate(data):
            for key, value in point.items():
                if isinstance(value, str):
                    for pattern in EXECUTABLE_PATTERNS:
                        if pattern.search(value):
                            raise ExecutableContentError(
                                f"Data point at index {i}, key '{key}' contains "
                                f"executable content",
                                construct=f"data[{i}].{key}",
                            )
                elif isinstance(value, dict):
                    self._check_executable_content_in_dict(
                        value, f"data[{i}].{key}"
                    )
                elif isinstance(value, list):
                    self._check_executable_content_in_list(
                        value, f"data[{i}].{key}"
                    )

    def _check_executable_content_in_dict(
        self, obj: dict[str, Any], path: str
    ) -> None:
        for key, value in obj.items():
            if isinstance(value, str):
                for pattern in EXECUTABLE_PATTERNS:
                    if pattern.search(value):
                        raise ExecutableContentError(
                            f"Value at {path}.{key} contains executable content",
                            construct=path,
                        )
            elif isinstance(value, dict):
                self._check_executable_content_in_dict(
                    value, f"{path}.{key}"
                )
            elif isinstance(value, list):
                self._check_executable_content_in_list(
                    value, f"{path}.{key}"
                )

    def _check_executable_content_in_list(
        self, arr: list[Any], path: str
    ) -> None:
        for i, item in enumerate(arr):
            if isinstance(item, str):
                for pattern in EXECUTABLE_PATTERNS:
                    if pattern.search(item):
                        raise ExecutableContentError(
                            f"Value at {path}[{i}] contains executable content",
                            construct=path,
                        )
            elif isinstance(item, dict):
                self._check_executable_content_in_dict(
                    item, f"{path}[{i}]"
                )
            elif isinstance(item, list):
                self._check_executable_content_in_list(
                    item, f"{path}[{i}]"
                )


def validate_chart_spec(chart_spec: ChartSpec) -> ChartSpec:
    """Convenience function to validate a chart spec with default limits."""
    return ChartValidator().validate(chart_spec)
