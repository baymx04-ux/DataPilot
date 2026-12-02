"""DataPilot sandbox runner (trusted code).

Executes generated analysis code inside the restricted Docker sandbox.

The runner is invoked by the trusted sandbox manager (Prompt 21), never by
the model. It:

1. Loads the job's CSV into a pandas DataFrame named ``df``.
2. Provides only the approved helpers (``pd``, ``ddb``).
3. Executes the generated code in a restricted namespace.
4. Captures bounded stdout/stderr and the ``result`` variable.
5. Writes a bounded JSON output document to --output.

The generated code itself must assign its final result to the variable
``result`` (JSON-compatible) and optionally populate ``chart_spec``.

This runner is trusted application code. It uses ``exec()`` to run the
generated code, but only inside the Docker container whose restrictions
(network none, non-root, read-only fs, no capabilities, timeouts, etc.)
are enforced by the trusted sandbox manager — never by the model.
"""

from __future__ import annotations

import argparse
import builtins
import io
import json
import os
import sys
import time
import traceback
from typing import Any

import duckdb as ddb
import pandas as pd

# --- Contract constants (mirror IMPLEMENTATION_PLAN.md Section 10) ---

MAX_OUTPUT_BYTES = 1_000_000  # ~1 MiB bound on stdout/stderr + result text
RESULT_SIZE_LIMIT = 50_000    # max characters of serialized result text
CHART_MAX_POINTS = 1000
CHART_MAX_CATEGORIES = 50

INPUT_PATH = "/input/data.csv"
OUTPUT_PATH = "/output/result.json"


def _truncate(text: str, limit: int) -> tuple[str, bool]:
    if len(text) <= limit:
        return text, False
    return text[:limit] + f"\n...[truncated, {len(text) - limit} more chars]", True


def _is_json_serializable(value: Any) -> bool:
    try:
        json.dumps(value)
        return True
    except (TypeError, ValueError):
        return False


def _validate_result(result: Any) -> Any:
    """Ensure the result is JSON-compatible and bounded."""
    if result is None:
        return None
    if isinstance(result, (str, int, float, bool)):
        return result
    if isinstance(result, (list, tuple)):
        return [_validate_result(v) for v in result]
    if isinstance(result, dict):
        return {str(k): _validate_result(v) for k, v in result.items()}
    # Fall back to string representation for anything else
    return str(result)


def _validate_chart_spec(chart_spec: Any) -> Any:
    """Bound and validate an optional chart_spec.

    Rejects anything that is not a plain JSON document with allowed keys
    and bounded sizes.
    """
    if not isinstance(chart_spec, dict):
        return None
    allowed_keys = {"chart_type", "title", "x_column", "y_column", "data"}
    filtered: dict[str, Any] = {}
    for key, value in chart_spec.items():
        if key not in allowed_keys:
            continue
        if key == "data":
            if isinstance(value, list):
                filtered[key] = value[:CHART_MAX_POINTS]
            else:
                filtered[key] = []
        elif key in ("title", "x_column", "y_column"):
            if isinstance(value, str):
                filtered[key] = value[:CHART_MAX_CATEGORIES]
        elif key == "chart_type":
            if isinstance(value, str) and value in (
                "bar", "line", "scatter", "pie",
            ):
                filtered[key] = value
    if "chart_type" not in filtered:
        filtered["chart_type"] = "bar"
    return filtered


def _build_namespace(df: pd.DataFrame) -> dict:
    """Build the execution namespace.

    Only ``df``, ``pd`` and ``ddb`` are exposed. ``builtins`` access is
    limited to safe names via a restricted ``__builtins__`` mapping.
    """
    safe_builtins = {
        name: getattr(builtins, name)
        for name in (
        "abs", "all", "any", "bin", "bool", "chr", "dict", "divmod",
        "enumerate", "filter", "float", "format", "frozenset", "hex",
        "int", "isinstance", "issubclass", "len", "list", "map", "max",
        "min", "next", "oct", "ord", "pow", "print", "range", "repr",
        "reversed", "round", "set", "slice", "sorted", "str", "sum",
        "tuple", "type", "zip", "True", "False", "None",
        )
        if hasattr(builtins, name)
    }
    namespace = {
        "__builtins__": safe_builtins,
        "df": df,
        "pd": pd,
        "ddb": ddb,
        "result": None,
        "chart_spec": None,
    }
    return namespace


def _capture_output(func, *args, **kwargs):
    """Run func, capturing stdout/stderr up to MAX_OUTPUT_BYTES each.

    Returns (stdout, stderr, truncated) where truncated is True if either
    stream was truncated.
    """
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    old_stdout, old_stderr = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = stdout_buf, stderr_buf
    try:
        func(*args, **kwargs)
    finally:
        sys.stdout, sys.stderr = old_stdout, old_stderr
    stdout, stdout_trunc = _truncate(stdout_buf.getvalue(), MAX_OUTPUT_BYTES)
    stderr, stderr_trunc = _truncate(stderr_buf.getvalue(), MAX_OUTPUT_BYTES)
    return stdout, stderr, stdout_trunc or stderr_trunc


def run_code(code: str, input_path: str, output_path: str, timeout: int) -> dict:
    """Execute generated code under the sandbox contract.

    Returns the output dict. Does not raise on code errors — they are
    captured and returned as a non-zero exit_code with stderr details.
    """
    start = time.monotonic()
    status = "ok"
    exit_code = 0
    stdout = ""
    stderr = ""
    result = None
    chart_spec = None
    truncated = False

    # Load the dataset into df (read-only input path).
    try:
        df = pd.read_csv(input_path)
    except Exception as exc:  # noqa: BLE001
        stderr = f"Failed to load dataset: {exc}\n"
        status = "error"
        exit_code = 1
        df = None

    if df is not None:
        namespace = _build_namespace(df)

        def _execute():
            exec(code, namespace)  # noqa: S102 — trusted runner, sandboxed container

        try:
            stdout, stderr, output_truncated = _capture_output(_execute)
            truncated = truncated or output_truncated
        except SystemExit as exc:
            exit_code = int(exc.code) if isinstance(exc.code, int) else 1
            stderr += f"\nSystemExit(code={exc.code})\n"
        except TimeoutError:
            status = "timeout"
            exit_code = 124
            stderr += "Execution exceeded wall-clock timeout\n"
        except Exception as exc:  # noqa: BLE001
            status = "error"
            exit_code = 1
            stderr += "".join(traceback.format_exception_only(type(exc), exc))

        # Extract result and chart_spec from the namespace.
        raw_result = namespace.get("result")
        if raw_result is not None:
            try:
                result = _validate_result(raw_result)
            except Exception as exc:  # noqa: BLE001
                stderr += f"\nFailed to serialize result: {exc}\n"
                result = None

        raw_chart = namespace.get("chart_spec")
        if raw_chart is not None:
            chart_spec = _validate_chart_spec(raw_chart)

    duration_ms = int((time.monotonic() - start) * 1000)

    # Bound result text; mark truncated if it exceeded the limit.
    result_text = json.dumps(result, default=str) if result is not None else ""
    if len(result_text) > RESULT_SIZE_LIMIT:
        truncated = True
        result_text = result_text[:RESULT_SIZE_LIMIT]
        try:
            result = json.loads(result_text)
        except (json.JSONDecodeError, ValueError):
            result = result_text

    output = {
        "status": status,
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": exit_code,
        "duration_ms": duration_ms,
        "result": result,
        "chart_spec": chart_spec,
        "truncated": truncated,
    }

    # Write output atomically to the output path.
    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    tmp_path = output_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(output, fh)
    os.replace(tmp_path, output_path)

    return output


def main() -> None:
    parser = argparse.ArgumentParser(
        description="DataPilot sandbox runner"
    )
    parser.add_argument("--code", required=True, help="Python code to execute")
    parser.add_argument(
        "--input", default=INPUT_PATH, help="Path to input CSV (read-only)"
    )
    parser.add_argument(
        "--output", default=OUTPUT_PATH, help="Path to write result JSON"
    )
    parser.add_argument(
        "--timeout", type=int, default=20, help="Wall-clock timeout seconds"
    )
    args = parser.parse_args()

    run_code(args.code, args.input, args.output, args.timeout)


if __name__ == "__main__":
    main()
