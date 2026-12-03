"""Response composition service for DataPilot.

Composes final, trustworthy answers from verified execution output.
Only facts grounded in actual sandbox results and verification evidence
are included — no hallucinated metrics, rows, totals, or chart values.
"""

from __future__ import annotations

from typing import Any

from app.services.ai.schemas import PlanResponse
from app.services.sandbox.output import ChartSpec, SandboxOutput
from app.services.verification.service import VerificationResult


class ResponseComposer:
    """Compose the final answer from actual execution output and verification
    evidence.

    The response must:
    - answer the user's question directly
    - explain important calculations in plain language
    - reference tables or charts only when backed by actual output
    - disclose assumptions and limitations
    - clearly state verification status
    - never invent metrics, rows, totals, chart values or verification success
    """

    def compose(
        self,
        *,
        question: str,
        schema: dict[str, str],
        plan: PlanResponse,
        code_explanation: str | None = None,
        sandbox_output: SandboxOutput | None = None,
        verification_result: VerificationResult | None = None,
        execution_error: str | None = None,
    ) -> str:
        """Compose the final answer.

        Args:
            question: The user's original natural-language question.
            schema: Dataset column name -> type mapping (structural metadata).
            plan: The validated analysis plan.
            code_explanation: Explanation from the code generator (actual
                pipeline output, not invented by the composer).
            sandbox_output: Validated sandbox output (result, chart spec, etc.).
            verification_result: Optional independent verification result.
            execution_error: Error message if execution failed.

        Returns:
            A plain-language answer string grounded only in actual output.
        """
        # Execution failure — say so honestly, do not invent a result.
        if execution_error or (
            sandbox_output is not None and sandbox_output.status != "ok"
        ):
            return self._compose_failure(
                question=question,
                execution_error=execution_error,
                sandbox_output=sandbox_output,
            )

        # No sandbox output at all — analysis did not produce a result.
        if sandbox_output is None:
            return self._compose_no_result(question=question)

        parts: list[str] = []

        # 1. Direct answer to the question
        direct_answer = self._build_direct_answer(
            question=question,
            plan=plan,
            result=sandbox_output.result,
        )
        parts.append(direct_answer)

        # Code generator's explanation (actual pipeline output)
        if code_explanation:
            parts.append(f"\n{code_explanation}")

        # 2. Plain-language explanation of the calculation
        explanation = self._build_explanation(
            plan=plan,
            schema=schema,
            result=sandbox_output.result,
        )
        if explanation:
            parts.append(f"\nHow this was calculated:\n{explanation}")

        # 3. Actual result value (bounded, JSON-safe)
        if sandbox_output.result is not None:
            result_line = self._format_result(sandbox_output.result)
            parts.append(f"\nResult:\n{result_line}")

        # 4. Chart reference — only when backed by actual chart spec
        if sandbox_output.chart_spec is not None:
            chart_line = self._format_chart_reference(sandbox_output.chart_spec)
            parts.append(f"\nChart:\n{chart_line}")

        # 5. Verification status — clearly stated, never invented
        verification_line = self._format_verification(verification_result)
        if verification_line:
            parts.append(f"\nVerification:\n{verification_line}")

        # 6. Assumptions and limitations — only from actual plan/evidence
        limitations = self._build_limitations(
            plan=plan,
            verification_result=verification_result,
            truncated=sandbox_output.truncated,
        )
        if limitations:
            parts.append(f"\nAssumptions and limitations:\n{limitations}")

        return "\n".join(parts)

    # ── Failure states ──────────────────────────────────────────────

    def _compose_failure(
        self,
        *,
        question: str,
        execution_error: str | None,
        sandbox_output: SandboxOutput | None,
    ) -> str:
        """Compose an honest failure response."""
        lines: list[str] = []
        lines.append("I was unable to complete the analysis for your question.")
        lines.append(f"\nYour question: {question}")

        if sandbox_output is not None:
            if sandbox_output.status == "timeout":
                lines.append(
                    "\nThe analysis ran longer than the allowed time limit and was stopped."
                )
            elif sandbox_output.status == "blocked":
                lines.append(
                    "\nThe analysis was blocked because the generated code did not meet safety requirements."
                )
            elif sandbox_output.status == "error":
                lines.append(f"\nThe analysis encountered an error during execution.")
                if sandbox_output.stderr:
                    lines.append(f"Details: {sandbox_output.stderr[:500]}")

        if execution_error:
            lines.append(f"\nError: {execution_error[:500]}")

        lines.append(
            "\nPlease try rephrasing your question or contact support if the issue persists."
        )
        return "\n".join(lines)

    def _compose_no_result(self, *, question: str) -> str:
        """Compose a response when no output was produced."""
        return (
            "I was unable to complete the analysis for your question.\n\n"
            f"Your question: {question}\n\n"
            "No result was produced. Please try again or contact support."
        )

    # ── Direct answer ───────────────────────────────────────────────

    def _build_direct_answer(
        self,
        *,
        question: str,
        plan: PlanResponse,
        result: Any,
    ) -> str:
        """Build a direct answer to the user's question using only actual
        result values. Never invents metrics or totals."""
        intent = plan.intent
        result_description = plan.steps[-1] if plan.steps else ""

        # Use the result_description from the plan as a starting point,
        # but only include actual values from the sandbox result.
        answer_parts: list[str] = []

        # Start with what was asked
        answer_parts.append(f"Based on your dataset, here is the answer to: \"{question}\"")

        # Include the actual result value in plain language
        if result is not None:
            value_str = self._format_result_value(result)
            answer_parts.append(f"The result is: {value_str}")
        else:
            answer_parts.append(
                "No numeric result was returned by the analysis code."
            )

        return " ".join(answer_parts)

    def _format_result_value(self, value: Any) -> str:
        """Format a result value for plain-language display."""
        if isinstance(value, bool):
            return "yes" if value else "no"
        if isinstance(value, float):
            return f"{value:g}"
        if isinstance(value, int):
            return str(value)
        if isinstance(value, str):
            return value
        if isinstance(value, list):
            if not value:
                return "an empty list"
            return f"{len(value)} item(s): " + ", ".join(
                self._format_result_value(v) for v in value[:5]
            )
        if isinstance(value, dict):
            items = list(value.items())[:5]
            pairs = [f"{k}={self._format_result_value(v)}" for k, v in items]
            suffix = "..." if len(value) > 5 else ""
            return "{" + ", ".join(pairs) + "}" + suffix
        return str(value)

    # ── Plain-language explanation ──────────────────────────────────

    def _build_explanation(
        self,
        *,
        plan: PlanResponse,
        schema: dict[str, str],
        result: Any,
    ) -> str:
        """Build a plain-language explanation of the calculation from the
        plan and actual result. Never invents calculation details."""
        lines: list[str] = []

        # State what was analyzed using only schema columns
        if plan.required_columns:
            cols = ", ".join(plan.required_columns)
            lines.append(
                f"I used the column(s): {cols}. "
                "These were confirmed present in your dataset."
            )

        # Describe the intent in plain language
        intent_desc = self._intent_to_plain_language(plan.intent)
        lines.append(f"The analysis performed: {intent_desc}.")

        # Reference the actual steps from the plan (not invented)
        if plan.steps:
            lines.append("Steps taken:")
            for i, step in enumerate(plan.steps, 1):
                lines.append(f"  {i}. {step}")

        return " ".join(lines)

    def _intent_to_plain_language(self, intent: str) -> str:
        """Convert the technical intent to plain language."""
        mapping = {
            "aggregate": "Summarize one or more numeric columns",
            "filter": "Select rows matching a condition",
            "sort_top_n": "Sort and show the top N rows",
            "group_by": "Group rows by a column and compute summaries",
            "descriptive_statistics": "Compute summary statistics",
            "missing_value_analysis": "Check for missing or empty values",
            "duplicate_detection": "Find duplicate rows",
            "visualization_request": "Create a chart",
        }
        return mapping.get(intent, f"Perform {intent} analysis")

    # ── Result formatting ───────────────────────────────────────────

    def _format_result(self, result: Any) -> str:
        """Format the full result for display."""
        return self._format_result_value(result)

    # ── Chart reference (only backed by actual spec) ────────────────

    def _format_chart_reference(self, chart_spec: ChartSpec) -> str:
        """Reference a chart only when it has an actual spec from the
        sandbox output. Never invent chart data."""
        parts: list[str] = []
        parts.append(
            f"A {chart_spec.chart_type} chart was generated for this analysis."
        )
        if chart_spec.title:
            parts.append(f"Title: {chart_spec.title}")
        if chart_spec.x_column:
            parts.append(f"X-axis: {chart_spec.x_column}")
        if chart_spec.y_column:
            parts.append(f"Y-axis: {chart_spec.y_column}")
        if chart_spec.data is not None:
            parts.append(f"Data points: {len(chart_spec.data)}")
        else:
            parts.append("No chart data was returned.")
        return " ".join(parts)

    # ── Verification status ─────────────────────────────────────────

    def _format_verification(
        self,
        verification_result: VerificationResult | None,
    ) -> str:
        """Format the verification status clearly. Never invents
        verification success — only reports what was actually observed."""
        if verification_result is None:
            return (
                "Independent verification was not requested for this analysis."
            )

        status = verification_result.comparison_status
        metric = verification_result.metric_name

        if status == "verified":
            return (
                f"Independent verification ({metric}): verified. "
                "An independent calculation using DuckDB matched the "
                "sandbox result within the defined tolerance."
            )
        if status == "mismatch":
            primary = verification_result.primary_value_json
            independent = verification_result.independent_value_json
            return (
                f"Independent verification ({metric}): mismatch. "
                f"The independent DuckDB calculation ({independent}) did not "
                f"match the sandbox result ({primary}). The result should "
                "not be treated as verified."
            )
        if status == "not_applicable":
            return (
                f"Independent verification ({metric}): not applicable. "
                "No independent check was available for this metric type."
            )
        if status == "verification_error":
            explanation = verification_result.explanation or "unknown error"
            return (
                f"Independent verification ({metric}): error. "
                f"The independent check could not be completed: {explanation}"
            )
        if status == "unverified":
            return (
                f"Independent verification ({metric}): unverified. "
                "The result was not independently confirmed."
            )

        # Unknown status — report honestly without inventing meaning
        return f"Independent verification ({metric}): {status}."

    # ── Assumptions and limitations ─────────────────────────────────

    def _build_limitations(
        self,
        *,
        plan: PlanResponse,
        verification_result: VerificationResult | None,
        truncated: bool,
    ) -> str:
        """Build assumptions and limitations from actual plan/evidence."""
        parts: list[str] = []

        # Assumptions from the plan (not invented)
        if plan.assumptions:
            parts.append("Assumptions made during planning:")
            for assumption in plan.assumptions:
                parts.append(f"  - {assumption}")

        # Limitations from verification
        if verification_result is not None:
            if verification_result.comparison_status == "not_applicable":
                parts.append(
                    "Limitation: Independent verification is not available "
                    "for this metric type."
                )
            elif verification_result.comparison_status == "verification_error":
                parts.append(
                    "Limitation: Independent verification encountered an error "
                    "and could not confirm the result."
                )
            elif verification_result.comparison_status == "mismatch":
                parts.append(
                    "Limitation: Independent verification did not match the "
                    "sandbox result. Treat the result as unconfirmed."
                )

        # Truncation notice
        if truncated:
            parts.append(
                "Limitation: Some output was truncated due to size limits."
            )

        # General limitation about column scope
        if plan.required_columns:
            parts.append(
                "Limitation: Only the columns identified in the plan were used; "
                "other columns in the dataset were not analyzed."
            )

        if not parts:
            return ""

        return " ".join(parts)
