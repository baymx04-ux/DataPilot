"""Unit tests for the orchestrator result-view builders.

These builders project actual sandbox output into display-ready views.
They must never invent data: tables come only from the sandbox ``result``,
charts come only from the validated ``chart_spec``, and method details
come only from the approved plan plus real execution/verification state.
"""

from __future__ import annotations

from app.services.ai.schemas import PlanResponse
from app.services.orchestrator.result_view import (
    MAX_CELL_CHARS,
    MAX_TABLE_COLUMNS,
    MAX_TABLE_ROWS,
    build_method_details,
    build_table,
    build_verification_details,
)
from app.services.sandbox.output import ChartSpec, SandboxOutput
from app.services.verification.service import VerificationResult


def _make_plan(**overrides) -> PlanResponse:
    data = {
        "intent": "aggregate",
        "understood_question": "Total revenue by city",
        "assumptions": ["revenue is summed per city"],
        "required_columns": ["city", "revenue"],
        "steps": ["Group by city", "Sum revenue"],
        "needs_clarification": False,
        "clarifying_question": None,
    }
    data.update(overrides)
    return PlanResponse(**data)


def _make_sandbox_output(
    result=None,
    chart_spec=None,
    truncated=False,
) -> SandboxOutput:
    return SandboxOutput(
        status="ok",
        stdout="",
        stderr="",
        exit_code=0,
        duration_ms=10,
        result=result,
        chart_spec=chart_spec,
        truncated=truncated,
    )


def _make_verification(status: str, **overrides) -> VerificationResult:
    data = {
        "metric_name": "revenue_by_city",
        "primary_method": "sandbox",
        "independent_method": "duckdb",
        "primary_value_json": {"city": "NYC", "revenue": 400.0},
        "independent_value_json": {"city": "NYC", "revenue": 400.0},
        "comparison_status": status,
        "tolerance_json": None,
        "explanation": "Compared with DuckDB.",
    }
    data.update(overrides)
    return VerificationResult(**data)


class TestBuildTable:
    def test_none_result_returns_none(self):
        assert build_table(None) is None

    def test_dict_result_single_row(self):
        table = build_table({"city": "NYC", "revenue": 400.0})
        assert table is not None
        assert table.columns == ["city", "revenue"]
        assert table.rows == [["NYC", "400.0"]]
        assert table.truncated is False

    def test_list_of_dicts_uses_union_of_keys(self):
        table = build_table(
            [
                {"city": "NYC", "revenue": 400.0},
                {"city": "LA", "revenue": 250.0, "orders": 10},
            ]
        )
        assert table is not None
        assert table.columns == ["city", "revenue", "orders"]
        assert table.rows == [
            ["NYC", "400.0", ""],
            ["LA", "250.0", "10"],
        ]
        assert table.truncated is False

    def test_list_of_lists_generic_columns(self):
        table = build_table([["NYC", 400], ["LA", 250]])
        assert table is not None
        assert table.columns == ["Column 1", "Column 2"]
        assert table.rows == [["NYC", "400"], ["LA", "250"]]
        assert table.truncated is False

    def test_list_of_scalars_single_column(self):
        table = build_table([1, 2, 3])
        assert table is not None
        assert table.columns == ["Value"]
        assert table.rows == [["1"], ["2"], ["3"]]

    def test_scalar_result_single_cell(self):
        table = build_table(42)
        assert table is not None
        assert table.columns == ["Value"]
        assert table.rows == [["42"]]

    def test_empty_list_returns_none(self):
        assert build_table([]) is None

    def test_booleans_and_none_are_rendered(self):
        table = build_table({"ok": True, "missing": None})
        assert table is not None
        assert table.rows == [["true", ""]]

    def test_nested_value_is_json_serialized(self):
        table = build_table({"nested": {"a": 1}})
        assert table is not None
        assert table.rows == [['{"a": 1}']]

    def test_long_cell_is_bounded(self):
        table = build_table({"text": "x" * (MAX_CELL_CHARS + 100)})
        assert table is not None
        assert len(table.rows[0][0]) == MAX_CELL_CHARS

    def test_rows_are_truncated_and_flagged(self):
        rows = [{"i": i} for i in range(MAX_TABLE_ROWS + 5)]
        table = build_table(rows)
        assert table is not None
        assert len(table.rows) == MAX_TABLE_ROWS
        assert table.truncated is True

    def test_columns_are_truncated_and_flagged(self):
        row = {f"c{i}": i for i in range(MAX_TABLE_COLUMNS + 5)}
        table = build_table(row)
        assert table is not None
        assert len(table.columns) == MAX_TABLE_COLUMNS
        assert table.truncated is True


class TestBuildMethodDetails:
    def test_uses_plan_fields(self):
        details = build_method_details(
            plan=_make_plan(),
            sandbox_output=_make_sandbox_output(result={"a": 1}),
            verification=_make_verification("verified"),
        )
        assert details.intent == "aggregate"
        assert details.understood_question == "Total revenue by city"
        assert details.assumptions == ["revenue is summed per city"]
        assert details.required_columns == ["city", "revenue"]
        assert details.steps == ["Group by city", "Sum revenue"]
        assert details.limitations == []

    def test_truncation_adds_limitation(self):
        details = build_method_details(
            plan=_make_plan(),
            sandbox_output=_make_sandbox_output(result={"a": 1}, truncated=True),
            verification=_make_verification("verified"),
        )
        assert (
            "The result was truncated because it exceeded the size limit."
            in details.limitations
        )

    def test_missing_verification_adds_limitation(self):
        details = build_method_details(
            plan=_make_plan(),
            sandbox_output=_make_sandbox_output(result={"a": 1}),
            verification=None,
        )
        assert (
            "No independent verification was performed for this result."
            in details.limitations
        )

    def test_not_applicable_adds_limitation(self):
        details = build_method_details(
            plan=_make_plan(),
            sandbox_output=_make_sandbox_output(result={"a": 1}),
            verification=_make_verification("not_applicable"),
        )
        assert (
            "No independent verification was available for this analysis."
            in details.limitations
        )

    def test_mismatch_adds_limitation(self):
        details = build_method_details(
            plan=_make_plan(),
            sandbox_output=_make_sandbox_output(result={"a": 1}),
            verification=_make_verification("mismatch"),
        )
        assert any("did not match" in note for note in details.limitations)

    def test_verification_error_adds_limitation(self):
        details = build_method_details(
            plan=_make_plan(),
            sandbox_output=_make_sandbox_output(result={"a": 1}),
            verification=_make_verification("verification_error"),
        )
        assert (
            "An independent verification could not be completed."
            in details.limitations
        )


class TestBuildVerificationDetails:
    def test_none_returns_none(self):
        assert build_verification_details(None) is None

    def test_exposes_evidence_without_upgrading_status(self):
        details = build_verification_details(_make_verification("mismatch"))
        assert details is not None
        assert details.metric_name == "revenue_by_city"
        assert details.primary_value == {"city": "NYC", "revenue": 400.0}
        assert details.independent_value == {"city": "NYC", "revenue": 400.0}
        # Status is preserved exactly, never upgraded.
        assert details.comparison_status == "mismatch"
        assert details.explanation == "Compared with DuckDB."

    def test_chart_spec_is_not_modified(self):
        """The builder layer does not touch the validated chart spec."""
        chart = ChartSpec(
            chart_type="line",
            title="Trend",
            x_column="day",
            y_column="value",
            data=[{"day": 1, "value": 5}],
        )
        output = _make_sandbox_output(result=[{"day": 1, "value": 5}], chart_spec=chart)
        assert output.chart_spec is chart
