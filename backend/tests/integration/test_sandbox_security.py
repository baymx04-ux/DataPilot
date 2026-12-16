"""Integration tests for sandbox security.

These tests require a running Docker daemon and the ``datapilot-sandbox:latest``
image built (see sandbox/README.md). They verify that generated code executing
inside the restricted Docker container:

* Cannot access the network
* Cannot read arbitrary host files (path traversal blocked)
* Cannot access environment secrets
* Cannot access the Docker socket
* Is bounded by resource limits (PID limit)
* Produces bounded output
* Times out when exceeding the wall-clock limit
* Is cleaned up (container removed) after execution

Marked with ``pytest.mark.integration`` — run only when Docker is available:

    pytest tests/integration/test_sandbox_security.py
"""

import json
import tempfile
from pathlib import Path

import docker
import pytest

from app.core.config import settings
from app.services.sandbox.manager import SandboxManager
from app.services.sandbox.output import SandboxOutput, validate_sandbox_output

pytestmark = pytest.mark.integration

# Helper to run a snippet of Python code inside the sandbox container directly
# via the Docker SDK, bypassing the manager and runner's restricted builtins
# (to test container-level isolation with full Python builtins available).

_TEST_HARNESS = """
import contextlib
import io
import json
import os
import sys
import traceback

# Record the original process so forked children created by generated code
# cannot race with the parent and corrupt /output/result.json.
_initial_pid = os.getpid()

status = "ok"
exit_code = 0
result = None
stdout_buf = io.StringIO()
stderr_buf = io.StringIO()
stderr = ""

try:
    with open("/input/job_code.py", "r", encoding="utf-8") as fh:
        source = fh.read()
    namespace = {}
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        exec(compile(source, "job_code.py", "exec"), namespace, namespace)
    result = namespace.get("result")
except BaseException:
    status = "error"
    exit_code = 1
    stderr = traceback.format_exc()

stdout = stdout_buf.getvalue()[:1_000_000]
stderr = (stderr + stderr_buf.getvalue())[:1_000_000]
output = {
    "status": status,
    "stdout": stdout,
    "stderr": stderr,
    "exit_code": exit_code,
    "duration_ms": 0,
    "result": result,
    "chart_spec": None,
    "truncated": len(stdout_buf.getvalue()) > 1_000_000,
}
if os.getpid() != _initial_pid:
    os._exit(0)
with open("/output/result.json", "w", encoding="utf-8") as fh:
    json.dump(output, fh, default=str)
sys.exit(exit_code)
"""


def _run_in_container(
    code: str,
    image: str = "datapilot-sandbox:latest",
    extra_input_files: dict[str, str] | None = None,
):
    """Run code in the sandbox container and return the parsed result.json."""
    client = docker.from_env()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            input_dir = Path(tmp) / "input"
            output_dir = Path(tmp) / "output"
            input_dir.mkdir()
            output_dir.mkdir()
            # Create a tiny CSV dataset
            (input_dir / "data.csv").write_text("city,revenue\nNYC,100\nLA,200\n")
            (input_dir / "harness.py").write_text(_TEST_HARNESS)
            (input_dir / "job_code.py").write_text(code)
            for name, content in (extra_input_files or {}).items():
                (input_dir / name).write_text(content)

            container = client.containers.run(
                image=image,
                # Override the runner entrypoint so container-level isolation
                # is tested with unrestricted Python builtins inside the
                # already-restricted container.
                entrypoint=["python", "/input/harness.py"],
                volumes={
                    str(input_dir): {"bind": "/input", "mode": "ro"},
                    str(output_dir): {"bind": "/output", "mode": "rw"},
                },
                network_mode="none",
                user="datapilot",
                mem_limit="512m",
                cpu_quota=int(float("1.0") * 100000),
                cpu_period=100000,
                pids_limit=64,
                security_opt=["no-new-privileges"],
                cap_drop=["ALL"],
                read_only=True,
                detach=True,
                stdout=True,
                stderr=True,
            )
            try:
                try:
                    wait_result = container.wait(timeout=10)
                    exit_code = int(wait_result.get("StatusCode", 1))
                except Exception:
                    try:
                        container.kill()
                    except Exception:
                        pass
                    logs = container.logs().decode("utf-8", errors="replace")
                    return {
                        "status": "timeout",
                        "stderr": logs[:500],
                        "exit_code": 124,
                    }, 124

                output_file = output_dir / "result.json"
                if output_file.exists():
                    with open(output_file, "r", encoding="utf-8") as fh:
                        raw = json.load(fh)
                    try:
                        return validate_sandbox_output(raw).model_dump(), exit_code
                    except Exception:
                        return raw, exit_code
                else:
                    logs = container.logs().decode(
                        "utf-8", errors="replace"
                    )
                    return {
                        "status": "error",
                        "stderr": logs[:500],
                        "exit_code": exit_code,
                    }, exit_code
            finally:
                try:
                    container.remove(force=True)
                except Exception:
                    pass
    finally:
        client.close()


def test_network_isolation():
    """Generated code cannot open network connections."""
    code = (
        "import socket\n"
        "try:\n"
        "    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n"
        "    s.connect(('example.com', 80))\n"
        "    result = {'connected': True}\n"
        "except Exception as e:\n"
        "    result = {'connected': False, 'error': str(e)}\n"
    )
    output, exit_code = _run_in_container(code)
    assert output.get("status") == "ok"
    assert output.get("result", {}).get("connected") is False


def test_no_host_file_access():
    """Generated code cannot read arbitrary host files."""
    with tempfile.TemporaryDirectory() as tmp:
        host_secret = Path(tmp) / "host-secret.txt"
        host_secret.write_text("host-only-secret")
        code = f"result = open({str(host_secret)!r}).read()"
        output, exit_code = _run_in_container(code)
    # The host path is not mounted into the container.
    assert output.get("status") == "error" or output.get("result") is None


def test_no_environment_secrets():
    """Generated code cannot access environment variables."""
    code = (
        "import os\n"
        "result = {k: v for k, v in os.environ.items() if 'SECRET' in k.upper() or 'API' in k.upper() or 'PASS' in k.upper()}"
    )
    output, exit_code = _run_in_container(code)
    result = output.get("result", {})
    # Should be empty (no secrets in container env)
    assert result == {}


def test_no_docker_socket_access():
    """Generated code cannot access the Docker socket."""
    code = (
        "import os\n"
        "result = {'exists': os.path.exists('/var/run/docker.sock')}"
    )
    output, exit_code = _run_in_container(code)
    assert output.get("result", {}).get("exists") is False


def test_output_size_bounded():
    """Output larger than the limit is truncated."""
    code = (
        "print('x' * 2000000)\n"
        "result = {'ok': True}"
    )
    output, exit_code = _run_in_container(code)
    assert output.get("status") == "ok"
    assert len(output.get("stdout", "")) <= settings.SANDBOX_OUTPUT_LIMIT_BYTES + 200
    assert output.get("result") == {"ok": True}


def test_timeout_enforced():
    """Code that runs too long is killed with a timeout status."""
    code = (
        "import time\n"
        "time.sleep(60)\n"
        "result = {'done': True}"
    )
    output, exit_code = _run_in_container(code)
    assert output.get("status") == "timeout" or exit_code != 0


def test_process_limit_enforced():
    """Generated code cannot spawn unlimited processes."""
    code = (
        "import os\n"
        "pids = []\n"
        "for i in range(200):\n"
        "    try:\n"
        "        pids.append(os.fork())\n"
        "    except OSError:\n"
        "        break\n"
        "result = {'forked': len(pids)}"
    )
    output, exit_code = _run_in_container(code)
    # Should be bounded by pids_limit (64)
    result = output.get("result", {})
    assert result.get("forked", 0) < 200


def test_container_removed_after_execution():
    """Container is removed after execution (no leftover containers)."""
    client = docker.from_env()
    before = len(client.containers.list(all=True))
    try:
        code = "result = {'ok': True}"
        output, exit_code = _run_in_container(code)
        assert output.get("status") == "ok"
    finally:
        client.close()
    after = len(docker.from_env().containers.list(all=True))
    docker.from_env().close()
    assert after <= before
