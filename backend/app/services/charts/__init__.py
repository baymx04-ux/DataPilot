"""Chart validation package for DataPilot.

Provides validation of chart specifications returned from the sandbox
before they are stored or sent to the frontend. Only static, declarative
Plotly chart descriptions are accepted.
"""

from app.services.charts.exceptions import (
    ChartValidationError,
    ExecutableContentError,
    InvalidChartDataError,
    UnsupportedChartTypeError,
)
from app.services.charts.validator import (
    ALLOWED_CHART_TYPES,
    ChartValidator,
    MAX_CHART_CATEGORIES,
    MAX_CHART_POINTS,
    validate_chart_spec,
)

__all__ = [
    "ChartValidationError",
    "ExecutableContentError",
    "InvalidChartDataError",
    "UnsupportedChartTypeError",
    "ChartValidator",
    "validate_chart_spec",
    "ALLOWED_CHART_TYPES",
    "MAX_CHART_CATEGORIES",
    "MAX_CHART_POINTS",
]
