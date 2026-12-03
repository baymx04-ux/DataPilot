"""Exceptions raised by the chart validation service."""

from __future__ import annotations


class ChartValidationError(Exception):
    """Base exception for chart validation errors."""

    def __init__(self, message: str, construct: str | None = None) -> None:
        self.message = message
        self.construct = construct
        super().__init__(message)


class UnsupportedChartTypeError(ChartValidationError):
    """Raised when the chart type is not in the allowed set."""


class InvalidChartDataError(ChartValidationError):
    """Raised when chart data is malformed or inconsistent."""


class ExecutableContentError(ChartValidationError):
    """Raised when chart content contains executable code (JS/HTML)."""
