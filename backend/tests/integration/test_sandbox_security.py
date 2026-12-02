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
import os
import subprocess
import tempfile
from pathlib import Path

import pytest
import docker

from app.services.sandbox.manager import SandboxManager
from app.services.sandbox.output import SandboxOutput, validate_sandbox_output

pytestmark = pytest.mark.integration

# Helper to run a snippet of Python code inside the sandbox container directly
# via the Docker SDK, bypassing the manager (to test container-level isolation).


def _run_in_container(code: str, image: str = "datapilot-sandbox:latest"):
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

            container = client.containers.run(
                image=image,
                command=[
                    "python",
                    "/home/datapilot/runner.py",
                    "--code",
                    code,
                    "--input",
                    "/input/data.csv",
                    "--output",
                    "/output/result.json",
                    "--timeout",
                    "10",
                ],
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
            wait_result = container.wait(timeout=10)
            exit_code = int(wait_result.get("StatusCode", 1))

            output_file = output_dir / "result.json"
            if output_file.exists():
                with open(output_file, "r", encoding="utf-8") as fh:
                    raw = json.load(fh)
                try:
                    return validate_sandbox_output(raw), exit_code
                except Exception:
                    return raw, exit_code
            else:
                logs = container.logs().decode("utf-8", errors="replace")
                return {"status": "error", "stderr": logs[:500], "exit_code": exit_code}, exit_code
            container.remove(force=True)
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
    code = (
        "result = open('/etc/passwd').read()[:100]"
    )
    output, exit_code = _run_in_container(code)
    # Should either error or return empty (file not found in container)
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
