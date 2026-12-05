"""Build UI-facing result views from validated sandbox output.

These builders never invent data:

* Tables are a direct projection of the sandbox ``result`` value.
* Charts come only from the already-validated ``chart_spec``.
* Method details come only from the approved plan and actual execution /
  verification state.

The sandbox result is untrusted data, so table cells are stringified and
bounded. The frontend escapes cell text before rendering.
"""

from __future__ import annotations

import json
from typing import Any

from app.services.ai.schemas import PlanResponse
from app.services.orchestrator.schemas import (
    MethodDetails,
    TableData,
    VerificationDetails,
)
from app.services.sandbox.output import SandboxOutput
from app.services.verification.service import VerificationResult

# Bound the table so a large result cannot bloat the API response or the
# browser. The sandbox already bounds serialized result size; these limits
# keep the rendered table small and predictable.
MAX_TABLE_ROWS = 200
MAX_TABLE_COLUMNS = 50
MAX_CELL_CHARS = 500


def _stringify_cell(value: Any) -> str:
    """Convert a result value into a bounded, display-safe string."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (str, int, float)):
        return str(value)[:MAX_CELL_CHARS]
    try:
        text = json.dumps(value, default=str, ensure_ascii=False)
    except (TypeError, ValueError):
        text = str(value)
    return text[:MAX_CELL_CHARS]


def build_table(result: Any) -> TableData | None:
    """Project the sandbox ``result`` into a bounded table.

    Supported shapes:
    * dict -> single row with the dict keys as columns
    * list[dict] -> rows keyed by the union of dict keys
    * list[list] -> generic columns (Column 1..N)
    * list[scalar] -> single "Value" column
    * scalar -> single cell

    Returns None when there is no result to display.
    """
    if result is None:
        return None

    if isinstance(result, dict):
        keys = list(result.keys())[:MAX_TABLE_COLUMNS]
        columns = [str(k) for k in keys]
        row = [_stringify_cell(result[k]) for k in keys]
        return TableData(
            columns=columns,
            rows=[row],
            truncated=len(result) > MAX_TABLE_COLUMNS,
        )

    if isinstance(result, list):
        if not result:
            return None

        truncated = len(result) > MAX_TABLE_ROWS
        items = result[:MAX_TABLE_ROWS]

        if all(isinstance(item, dict) for item in items):
            columns: list[str] = []
            for item in items:
                for key in item.keys():
                    key_str = str(key)
                    if key_str not in columns:
                        columns.append(key_str)
            if len(columns) > MAX_TABLE_COLUMNS:
                columns = columns[:MAX_TABLE_COLUMNS]
                truncated = True
            rows = [
                [_stringify_cell(item.get(col)) for col in columns]
                for item in items
            ]
            return TableData(columns=columns, rows=rows, truncated=truncated)

        if all(isinstance(item, (list, tuple)) for item in items):
            width = max(len(item) for item in items)
            if width > MAX_TABLE_COLUMNS:
                width = MAX_TABLE_COLUMNS
                truncated = True
            columns = [f"Column {i + 1}" for i in range(width)]
            rows = [
                [
                    _stringify_cell(item[i]) if i < len(item) else ""
                    for i in range(width)
                ]
                for item in items
            ]
            return TableData(columns=columns, rows=rows, truncated=truncated)

        return TableData(
            columns=["Value"],
            rows=[[_stringify_cell(item)] for item in items],
            truncated=truncated,
        )

    return TableData(
        columns=["Value"],
        rows=[[_stringify_cell(result)]],
        truncated=False,
    )


def build_method_details(
    plan: PlanResponse,
    sandbox_output: SandboxOutput,
    verification: VerificationResult | None,
) -> MethodDetails:
    """Describe how the analysis was performed, from actual state only."""
    limitations: list[str] = []

    if sandbox_output.truncated:
        limitations.append(
            "The result was truncated because it exceeded the size limit."
        )

    if verification is None:
        limitations.append(
            "No independent verification was performed for this result."
        )
    elif verification.comparison_status == "not_applicable":
        limitations.append(
            "No independent verification was available for this analysis."
        )
    elif verification.comparison_status in ("unverified", "verification_error"):
        limitations.append(
            "An independent verification could not be completed."
        )
    elif verification.comparison_status == "mismatch":
        limitations.append(
            "The independent calculation did not match the primary result, "
            "so this result is not verified."
        )

    return MethodDetails(
        intent=plan.intent,
        understood_question=plan.understood_question,
        assumptions=list(plan.assumptions),
        required_columns=list(plan.required_columns),
        steps=list(plan.steps),
        limitations=limitations,
    )


def build_verification_details(
    verification: VerificationResult | None,
) -> VerificationDetails | None:
    """Expose verification evidence, or None when verification did not run."""
    if verification is None:
        return None
    return VerificationDetails(
        metric_name=verification.metric_name,
        primary_value=verification.primary_value_json,
        independent_value=verification.independent_value_json,
        comparison_status=verification.comparison_status,
        explanation=verification.explanation,
    )
