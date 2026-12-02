"""Unit tests for the sandbox runner (runner.py).

These tests exercise the runner logic directly without Docker. Actual
container restriction tests (network isolation, no secrets, no host file
access, capability dropping, etc.) are in Prompt 22.

The runner is trusted code that executes generated Python inside the
restricted Docker container. It is not the security boundary; the Docker
container restrictions enforced by the trusted sandbox manager are.
"""

import json
import os
import subprocess
import sys
import tempfile

import pandas as pd
import pytest

RUNNER = os.path.join(os.path.dirname(__file__), "..", "runner.py")


def _run_code(code: str, csv_path: str, timeout: int = 10) -> dict:
    """Run the sandbox runner with the given code and CSV, return parsed output."""
    out_path = csv_path + ".result.json"
    result = subprocess.run(
        [sys.executable, RUNNER, "--code", code, "--input", csv_path,
         "--output", out_path, "--timeout", str(timeout)],
        capture_output=True, text=True, timeout=timeout + 5,
    )
    assert result.returncode == 0, f"runner failed: {result.stderr}"
    with open(out_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _make_csv(tmp_path: str) -> str:
    df = pd.DataFrame({
        "city": ["NYC", "LA", "NYC", "LA"],
        "revenue": [100.0, 200.0, 300.0, 400.0],
        "name": ["Alice", "Bob", "Carol", "Dave"],
    })
    path = os.path.join(tmp_path, "data.csv")
    df.to_csv(path, index=False)
    return path


def test_valid_analysis_code():
    """Valid analysis code produces status ok and a bounded result."""
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = _make_csv(tmp)
        code = (
            "result = df.groupby('city')['revenue'].sum()."
            "reset_index().to_dict('records')"
        )
        output = _run_code(code, csv_path)

    assert output["status"] == "ok"
    assert output["exit_code"] == 0
    assert output["duration_ms"] >= 0
    assert output["truncated"] is False
    assert output["chart_spec"] is None
    assert len(output["result"]) == 2
    revenues = {r["city"]: r["revenue"] for r in output["result"]}
    assert revenues["NYC"] == 400.0
    assert revenues["LA"] == 600.0


def test_error_code_returns_nonzero_exit():
    """Code that raises returns status error and exit_code 1."""
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = _make_csv(tmp)
        code = "result = 1 / 0"
        output = _run_code(code, csv_path)

    assert output["status"] == "error"
    assert output["exit_code"] == 1
    assert "ZeroDivisionError" in output["stderr"]
    assert output["result"] is None


def test_chart_spec_extracted():
    """A valid chart_spec is extracted and bounded."""
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = _make_csv(tmp)
        code = (
            "chart_spec = {'chart_type': 'bar', 'title': 'Rev by city', "
            "'x_column': 'city', 'y_column': 'revenue'}"
            "\nresult = {'rows': len(df)}"
        )
        output = _run_code(code, csv_path)

    assert output["status"] == "ok"
    assert output["chart_spec"] is not None
    assert output["chart_spec"]["chart_type"] == "bar"
    assert output["chart_spec"]["title"] == "Rev by city"
    assert output["chart_spec"]["x_column"] == "city"
    assert output["chart_spec"]["y_column"] == "revenue"
    assert output["result"] == {"rows": 4}


def test_result_is_json_compatible():
    """Non-JSON-serializable results are converted to strings."""
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = _make_csv(tmp)
        code = "result = {'ts': set([1, 2, 3])}"
        output = _run_code(code, csv_path)

    assert output["status"] == "ok"
    # Should be serializable (converted via default=str)
    json.dumps(output["result"])


def test_output_is_bounded():
    """Very large stdout is truncated and marked truncated."""
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = _make_csv(tmp)
        # Produce more than MAX_OUTPUT_BYTES of stdout
        code = "print('x' * 2000000)\nresult = {'ok': True}"
        output = _run_code(code, csv_path)

    assert output["status"] == "ok"
    assert output["truncated"] is True
    assert len(output["stdout"]) <= 1_000_000 + 200  # truncation overhead


def test_duckdb_available():
    """duckdb is available as an approved helper."""
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = _make_csv(tmp)
        code = (
            "result = ddb.query('SELECT city, SUM(revenue) FROM df "
            "GROUP BY city').df().to_dict('records')"
        )
        output = _run_code(code, csv_path)

    assert output["status"] == "ok"
    assert output["exit_code"] == 0
    assert len(output["result"]) == 2


def test_df_is_dataframe():
    """df is a pandas DataFrame with the CSV contents."""
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = _make_csv(tmp)
        code = "result = {'rows': int(len(df)), 'cols': int(len(df.columns))}"
        output = _run_code(code, csv_path)

    assert output["status"] == "ok"
    assert output["result"] == {"rows": 4, "cols": 3}


def test_runner_writes_output_file():
    """The runner writes the result JSON to --output path."""
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = _make_csv(tmp)
        out_path = os.path.join(tmp, "out.json")
        code = "result = {'x': 1}"
        subprocess.run(
            [sys.executable, RUNNER, "--code", code, "--input", csv_path,
             "--output", out_path, "--timeout", "10"],
            capture_output=True, text=True, timeout=15,
        )
        assert os.path.exists(out_path)
        with open(out_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        assert data["result"] == {"x": 1}


def test_missing_input_file():
    """A missing input file returns status error."""
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = os.path.join(tmp, "nonexistent.csv")
        code = "result = 1"
        output = _run_code(code, csv_path)

    assert output["status"] == "error"
    assert output["exit_code"] == 1
    assert "Failed to load dataset" in output["stderr"]


def test_pandas_available():
    """pandas is available as pd."""
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = _make_csv(tmp)
        code = "result = {'version': pd.__version__}"
        output = _run_code(code, csv_path)

    assert output["status"] == "ok"
    assert "version" in output["result"]
