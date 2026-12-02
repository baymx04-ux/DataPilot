"""Unit tests for sandbox output validation (no Docker required).

Tests the Pydantic schema validation of sandbox output dicts produced by
the sandbox runner (app/services/sandbox/runner.py). Covers:

* valid output shapes
* rejection of extra/unknown fields
* stdout/stderr size bounding
* result size bounding
* chart spec validation (types, data points, string bounds)
* invalid/malformed output rejection
"""

import pytest

from app.core.config import settings
from app.services.sandbox.exceptions import SandboxOutputError
from app.services.sandbox.output import (
    MAX_CHART_CATEGORIES,
    MAX_CHART_POINTS,
    SandboxOutput,
    validate_sandbox_output,
)


def _minimal_output(**overrides) -> dict:
    base = {
        "status": "ok",
        "stdout": "",
        "stderr": "",
        "exit_code": 0,
        "duration_ms": 42,
        "result": None,
        "chart_spec": None,
        "truncated": False,
    }
    base.update(overrides)
    return base


def test_valid_output_parses():
    """A well-formed output dict parses into SandboxOutput."""
    output = validate_sandbox_output(_minimal_output())
    assert output.status == "ok"
    assert output.exit_code == 0
    assert output.result is None
    assert output.chart_spec is None
    assert output.truncated is False


def test_valid_output_with_result_and_chart():
    """Output with a result dict and chart spec parses correctly."""
    output = validate_sandbox_output(
        _minimal_output(
            result={"total": 100, "rows": [{"city": "NYC", "revenue": 400.0}]},
            chart_spec={
                "chart_type": "bar",
                "title": "Revenue by city",
                "x_column": "city",
                "y_column": "revenue",
                "data": [{"city": "NYC", "revenue": 400.0}],
            },
        )
    )
    assert output.result == {"total": 100, "rows": [{"city": "NYC", "revenue": 400.0}]}
    assert output.chart_spec.chart_type == "bar"
    assert output.chart_spec.title == "Revenue by city"
    assert output.chart_spec.x_column == "city"
    assert output.chart_spec.y_column == "revenue"
    assert len(output.chart_spec.data) == 1


def test_extra_field_rejected():
    """Extra keys not in the schema raise SandboxOutputError."""
    output = _minimal_output()
    output["unexpected_field"] = "should be rejected"
    with pytest.raises(SandboxOutputError):
        validate_sandbox_output(output)


def test_missing_required_field_rejected():
    """Missing a required field raises SandboxOutputError."""
    output = _minimal_output()
    del output["status"]
    with pytest.raises(SandboxOutputError):
        validate_sandbox_output(output)


def test_stdout_bounded():
    """Stdout longer than SANDBOX_OUTPUT_LIMIT_BYTES is truncated."""
    long_output = "x" * (settings.SANDBOX_OUTPUT_LIMIT_BYTES + 1000)
    validated = validate_sandbox_output(_minimal_output(stdout=long_output))
    assert len(validated.stdout) == settings.SANDBOX_OUTPUT_LIMIT_BYTES + len(
        "\n...[truncated, 1000 more chars]"
    )


def test_result_size_bounded():
    """Result larger than RESULT_SIZE_LIMIT is truncated."""
    big_result = {"data": "x" * 60_000}
    validated = validate_sandbox_output(_minimal_output(result=big_result))
    # Serialized size should be bounded
    import json

    assert len(json.dumps(validated.result, default=str)) <= 50_000 + 200


def test_chart_data_points_bounded():
    """Chart data exceeding MAX_CHART_POINTS is truncated."""
    big_data = [{"city": f"city_{i}", "revenue": i} for i in range(2000)]
    validated = validate_sandbox_output(
        _minimal_output(
            chart_spec={
                "chart_type": "bar",
                "data": big_data,
            }
        )
    )
    assert len(validated.chart_spec.data) == MAX_CHART_POINTS


def test_chart_strings_bounded():
    """Chart title/x_column/y_column exceeding MAX_CHART_CATEGORIES are truncated."""
    validated = validate_sandbox_output(
        _minimal_output(
            chart_spec={
                "chart_type": "bar",
                "title": "x" * 1000,
                "x_column": "y" * 1000,
                "y_column": "z" * 1000,
            }
        )
    )
    assert len(validated.chart_spec.title) <= MAX_CHART_CATEGORIES
    assert len(validated.chart_spec.x_column) <= MAX_CHART_CATEGORIES
    assert len(validated.chart_spec.y_column) <= MAX_CHART_CATEGORIES


def test_invalid_chart_type_rejected():
    """Invalid chart_type raises SandboxOutputError."""
    output = _minimal_output(
        chart_spec={"chart_type": "histogram"}
    )
    with pytest.raises(SandboxOutputError):
        validate_sandbox_output(output)


def test_invalid_status_rejected():
    """Invalid status raises SandboxOutputError."""
    output = _minimal_output(status="running")
    with pytest.raises(SandboxOutputError):
        validate_sandbox_output(output)


def test_non_dict_output_rejected():
    """Non-dict output raises SandboxOutputError."""
    with pytest.raises(SandboxOutputError):
        validate_sandbox_output("not a dict")
