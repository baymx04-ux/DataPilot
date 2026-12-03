"""Unit tests for the chart specification validation service.

Tests cover:
- valid chart specs for bar, line, scatter, pie
- rejection of unsupported chart types
- missing title, x_column, y_column
- inconsistent data keys across points
- data points exceeding max points
- unique categories exceeding max categories
- x_column/y_column not present in data keys
- executable content rejection (script tags, JS, HTML handlers)
- null handling in chart data
- empty data
"""

from __future__ import annotations

import pytest

from app.services.charts.exceptions import (
    ChartValidationError,
    ExecutableContentError,
    InvalidChartDataError,
    UnsupportedChartTypeError,
)
from app.services.charts.validator import ChartValidator, validate_chart_spec
from app.services.sandbox.output import ChartSpec


def _make_chart_spec(**overrides) -> ChartSpec:
    base: dict = {
        "chart_type": "bar",
        "title": "Revenue by city",
        "x_column": "city",
        "y_column": "revenue",
        "data": [
            {"city": "NYC", "revenue": 400.0},
            {"city": "London", "revenue": 300.0},
        ],
    }
    base.update(overrides)
    # Use model_construct to bypass Pydantic validation so the
    # ChartValidator can be tested independently for values that
    # Pydantic would reject at the schema level (e.g. unsupported
    # chart types, non-dict data points).
    return ChartSpec.model_construct(**base)


class TestChartValidatorValidCharts:
    """Valid chart specs should pass validation."""

    def test_valid_bar_chart(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="bar")
        result = validator.validate(spec)
        assert result.chart_type == "bar"
        assert result.title == "Revenue by city"

    def test_valid_line_chart(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="line")
        result = validator.validate(spec)
        assert result.chart_type == "line"

    def test_valid_scatter_chart(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="scatter")
        result = validator.validate(spec)
        assert result.chart_type == "scatter"

    def test_valid_pie_chart(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            chart_type="pie",
            title="Revenue share by city",
            x_column="city",
            y_column="revenue",
        )
        result = validator.validate(spec)
        assert result.chart_type == "pie"

    def test_convenience_function(self) -> None:
        spec = _make_chart_spec()
        result = validate_chart_spec(spec)
        assert result is spec

    def test_empty_data_is_valid(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(data=[])
        result = validator.validate(spec)
        assert result.data == []

    def test_data_none_is_valid(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(data=None)
        result = validator.validate(spec)
        assert result.data is None


class TestChartValidatorUnsupportedType:
    """Unsupported chart types must be rejected."""

    def test_histogram_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="histogram")
        with pytest.raises(UnsupportedChartTypeError):
            validator.validate(spec)

    def test_box_plot_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="box")
        with pytest.raises(UnsupportedChartTypeError):
            validator.validate(spec)

    def test_heatmap_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="heatmap")
        with pytest.raises(UnsupportedChartTypeError):
            validator.validate(spec)

    def test_error_has_construct(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="histogram")
        with pytest.raises(UnsupportedChartTypeError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "chart_type"


class TestChartValidatorMissingFields:
    """Required fields must be present."""

    def test_missing_title_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(title="")
        with pytest.raises(InvalidChartDataError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "title"

    def test_missing_x_column_rejected_for_bar(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="bar", x_column="")
        with pytest.raises(InvalidChartDataError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "x_column"

    def test_missing_y_column_rejected_for_bar(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="bar", y_column="")
        with pytest.raises(InvalidChartDataError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "y_column"

    def test_missing_x_column_rejected_for_line(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="line", x_column=None)
        with pytest.raises(InvalidChartDataError):
            validator.validate(spec)

    def test_missing_y_column_rejected_for_scatter(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="scatter", y_column=None)
        with pytest.raises(InvalidChartDataError):
            validator.validate(spec)

    def test_pie_requires_x_and_y(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            chart_type="pie", x_column="", y_column=""
        )
        with pytest.raises(InvalidChartDataError):
            validator.validate(spec)


class TestChartValidatorDataConsistency:
    """Data points must have consistent keys and valid structure."""

    def test_inconsistent_keys_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[
                {"city": "NYC", "revenue": 400.0},
                {"city": "London", "profit": 300.0},
            ]
        )
        with pytest.raises(InvalidChartDataError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "data[1]"

    def test_non_dict_data_point_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[{"city": "NYC", "revenue": 400.0}, "not a dict"]
        )
        with pytest.raises(InvalidChartDataError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "data[1]"

    def test_column_not_in_data_keys_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            x_column="nonexistent",
            data=[{"city": "NYC", "revenue": 400.0}],
        )
        with pytest.raises(InvalidChartDataError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "x_column"

    def test_y_column_not_in_data_keys_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            y_column="nonexistent",
            data=[{"city": "NYC", "revenue": 400.0}],
        )
        with pytest.raises(InvalidChartDataError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "y_column"


class TestChartValidatorBounds:
    """Chart data must respect size bounds."""

    def test_too_many_data_points_rejected(self) -> None:
        validator = ChartValidator(max_points=3)
        spec = _make_chart_spec(
            data=[
                {"city": "NYC", "revenue": 400.0},
                {"city": "London", "revenue": 300.0},
                {"city": "Tokyo", "revenue": 200.0},
                {"city": "Paris", "revenue": 100.0},
            ]
        )
        with pytest.raises(InvalidChartDataError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "data"

    def test_max_points_boundary_allowed(self) -> None:
        validator = ChartValidator(max_points=2)
        spec = _make_chart_spec(
            data=[
                {"city": "NYC", "revenue": 400.0},
                {"city": "London", "revenue": 300.0},
            ]
        )
        result = validator.validate(spec)
        assert len(result.data) == 2

    def test_too_many_categories_rejected(self) -> None:
        validator = ChartValidator(max_categories=3)
        spec = _make_chart_spec(
            data=[
                {"city": f"City {i}", "revenue": float(i)}
                for i in range(10)
            ]
        )
        with pytest.raises(InvalidChartDataError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "x_column"


class TestChartValidatorExecutableContent:
    """Executable content in chart data must be rejected."""

    def test_script_tag_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[{"city": "<script>alert(1)</script>", "revenue": 400.0}]
        )
        with pytest.raises(ExecutableContentError) as exc_info:
            validator.validate(spec)
        assert exc_info.value.construct == "data[0].city"

    def test_javascript_url_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[{"city": "javascript:alert(1)", "revenue": 400.0}]
        )
        with pytest.raises(ExecutableContentError):
            validator.validate(spec)

    def test_event_handler_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[{"city": "NYC onclick=evil()", "revenue": 400.0}]
        )
        with pytest.raises(ExecutableContentError):
            validator.validate(spec)

    def test_eval_call_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[{"city": "NYC eval(1)", "revenue": 400.0}]
        )
        with pytest.raises(ExecutableContentError):
            validator.validate(spec)

    def test_iframe_tag_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[{"city": "<iframe src='evil'></iframe>", "revenue": 400.0}]
        )
        with pytest.raises(ExecutableContentError):
            validator.validate(spec)

    def test_normal_strings_allowed(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[{"city": "New York City", "revenue": 400.0}]
        )
        result = validator.validate(spec)
        assert result.data[0]["city"] == "New York City"

    def test_executable_content_in_nested_dict_rejected(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[
                {
                    "city": "NYC",
                    "revenue": 400.0,
                    "meta": {"note": "<script>bad</script>"},
                }
            ]
        )
        with pytest.raises(ExecutableContentError):
            validator.validate(spec)


class TestChartValidatorNullHandling:
    """Null values in chart data should be handled consistently."""

    def test_null_in_numeric_column_allowed(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[
                {"city": "NYC", "revenue": 400.0},
                {"city": "London", "revenue": None},
            ]
        )
        result = validator.validate(spec)
        assert result.data[1]["revenue"] is None

    def test_null_in_category_column_allowed(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[
                {"city": "NYC", "revenue": 400.0},
                {"city": None, "revenue": 300.0},
            ]
        )
        result = validator.validate(spec)
        assert result.data[1]["city"] is None

    def test_all_null_column_allowed(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(
            data=[
                {"city": None, "revenue": None},
                {"city": None, "revenue": None},
            ]
        )
        result = validator.validate(spec)
        assert result.data == [
            {"city": None, "revenue": None},
            {"city": None, "revenue": None},
        ]


class TestChartValidatorErrorInheritance:
    """Exceptions should have proper inheritance for catching."""

    def test_all_errors_inherit_from_chart_validation_error(self) -> None:
        assert issubclass(UnsupportedChartTypeError, ChartValidationError)
        assert issubclass(InvalidChartDataError, ChartValidationError)
        assert issubclass(ExecutableContentError, ChartValidationError)

    def test_catch_base_catches_all(self) -> None:
        validator = ChartValidator()
        spec = _make_chart_spec(chart_type="histogram")
        with pytest.raises(ChartValidationError):
            validator.validate(spec)
