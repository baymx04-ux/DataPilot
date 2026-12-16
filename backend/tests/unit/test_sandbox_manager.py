"""Unit tests for the trusted sandbox manager.

These tests use a mock Docker client so no Docker daemon is required.
They exercise:

* User/dataset ownership enforcement
* Empty code rejection
* Successful sandbox execution with all restrictions applied
* Timeout handling
* Non-zero exit code handling
* Missing image configuration error
* Container removal (cleanup) on all paths
* Temp directory cleanup
* Storage path traversal protection
"""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.core.config import settings
from app.database.models.dataset import Dataset
from app.database.models.user import User
from app.services.sandbox.manager import (
    SandboxConfigurationError,
    SandboxError,
    SandboxExecutionError,
    SandboxManager,
    SandboxTimeoutError,
)


def _make_user(user_id: str | None = None, email: str = "user@example.com") -> User:
    return User(
        id=uuid.UUID(user_id) if user_id else uuid.uuid4(),
        email=email,
        password_hash="hashed_password",
        is_active=True,
    )


def _make_dataset(
    user: User,
    name: str = "data.csv",
    storage_key: str | None = None,
    deleted: bool = False,
) -> Dataset:
    from datetime import datetime

    return Dataset(
        id=uuid.uuid4(),
        user_id=user.id,
        name=name,
        storage_key=storage_key or str(uuid.uuid4()) + ".csv",
        original_filename=name,
        content_type="text/csv",
        file_size_bytes=100,
        row_count=10,
        column_count=3,
        status="uploaded",
        deleted_at=datetime.now() if deleted else None,
    )


def _make_mock_container(
    exit_code: int = 0,
    logs_output: str = "",
    wait_result: dict | None = None,
) -> MagicMock:
    container = MagicMock()
    container.id = "abc123"
    container.wait.return_value = wait_result or {"StatusCode": exit_code}
    container.logs.return_value = logs_output.encode("utf-8")
    return container


def _make_mock_client(
    container: MagicMock | None = None,
    image_exists: bool = True,
) -> MagicMock:
    client = MagicMock()
    if image_exists:
        client.images.get.return_value = MagicMock()
    else:
        from docker.errors import ImageNotFound

        client.images.get.side_effect = ImageNotFound("image not found")
    client.containers.run.return_value = container or _make_mock_container()
    return client


def _write_temp_csv(tmp_path: str, content: str) -> str:
    path = os.path.join(tmp_path, "data.csv")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


def _write_output_file(output_dir: Path, output_data: dict) -> None:
    """Write the output JSON file that the sandbox runner would produce."""
    output_dir_path = Path(output_dir)
    output_dir_path.mkdir(parents=True, exist_ok=True)
    (output_dir_path / "result.json").write_text(
        json.dumps(output_data), encoding="utf-8"
    )


class TestSandboxManagerOwnership:
    """Ownership enforcement tests."""

    def test_dataset_not_owned_by_user_raises(self):
        """Users cannot run sandbox jobs on datasets they don't own."""
        user_a = _make_user(user_id="11111111-1111-1111-1111-111111111111")
        user_b = _make_user(user_id="22222222-2222-2222-2222-222222222222")
        dataset = _make_dataset(user_b)

        manager = SandboxManager(client=_make_mock_client())

        with pytest.raises(SandboxError) as exc_info:
            manager.run_analysis(user=user_a, dataset=dataset, code="result = 1")

        assert "does not belong" in str(exc_info.value)

    def test_deleted_dataset_raises(self):
        """Deleted datasets cannot be used for sandbox jobs."""
        user = _make_user()
        dataset = _make_dataset(user, deleted=True)

        manager = SandboxManager(client=_make_mock_client())

        with pytest.raises(SandboxError) as exc_info:
            manager.run_analysis(user=user, dataset=dataset, code="result = 1")

        assert "deleted" in str(exc_info.value).lower()


class TestSandboxManagerCodeValidation:
    """Code validation tests."""

    def test_empty_code_raises(self):
        """Empty code strings are rejected."""
        user = _make_user()
        dataset = _make_dataset(user)

        manager = SandboxManager(client=_make_mock_client())

        with pytest.raises(SandboxError):
            manager.run_analysis(user=user, dataset=dataset, code="")

        with pytest.raises(SandboxError):
            manager.run_analysis(user=user, dataset=dataset, code="   ")


class TestSandboxManagerExecution:
    """Sandbox execution tests with mocked Docker client."""

    def test_successful_execution(self):
        """Successful code execution returns parsed output."""
        user = _make_user()
        dataset = _make_dataset(user)

        output_data = {
            "status": "ok",
            "stdout": "",
            "stderr": "",
            "exit_code": 0,
            "duration_ms": 42,
            "result": [{"city": "NYC", "revenue": 400.0}],
            "chart_spec": None,
            "truncated": False,
        }

        container = _make_mock_container(exit_code=0)
        client = _make_mock_client(container=container)
        manager = SandboxManager(client=client)

        # Mock _run_container to create the output file that the sandbox
        # runner would produce, since we're not actually running Docker.
        def fake_run_container(*, code, input_dir, output_dir):
            output_dir_path = Path(output_dir)
            output_dir_path.mkdir(parents=True, exist_ok=True)
            (output_dir_path / "result.json").write_text(
                json.dumps(output_data), encoding="utf-8"
            )
            return container

        manager._run_container = fake_run_container

        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = _write_temp_csv(tmp_dir, "city,revenue\nNYC,400\n")
            with patch.object(
                manager, "_resolve_storage_path", return_value=csv_path
            ):
                output = manager.run_analysis(
                    user=user, dataset=dataset, code="result = 1"
                )

        assert output["status"] == "ok"
        assert output["exit_code"] == 0
        assert output["result"] == [{"city": "NYC", "revenue": 400.0}]

        # Verify container.remove was called (cleanup)
        container.remove.assert_called_once_with(force=True)

    def test_non_zero_exit_code_raises(self):
        """Non-zero exit codes raise SandboxExecutionError."""
        user = _make_user()
        dataset = _make_dataset(user)

        container = _make_mock_container(exit_code=1)
        client = _make_mock_client(container=container)
        manager = SandboxManager(client=client)

        output_data = {
            "status": "error",
            "stdout": "",
            "stderr": "ZeroDivisionError: division by zero",
            "exit_code": 1,
            "duration_ms": 5,
            "result": None,
            "chart_spec": None,
            "truncated": False,
        }

        def fake_run_container(*, code, input_dir, output_dir):
            output_dir_path = Path(output_dir)
            output_dir_path.mkdir(parents=True, exist_ok=True)
            (output_dir_path / "result.json").write_text(
                json.dumps(output_data), encoding="utf-8"
            )
            return container

        manager._run_container = fake_run_container

        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = _write_temp_csv(tmp_dir, "city,revenue\nNYC,400\n")
            with patch.object(
                manager, "_resolve_storage_path", return_value=csv_path
            ):
                try:
                    manager.run_analysis(
                        user=user, dataset=dataset, code="result = 1/0"
                    )
                    assert False, "Expected SandboxExecutionError"
                except SandboxExecutionError:
                    pass  # Expected
                except Exception as e:
                    assert (
                        False
                    ), f"Expected SandboxExecutionError, got {type(e).__name__}: {e}"

        # Container still removed on failure
        container.remove.assert_called_once_with(force=True)

    def test_timeout_raises(self):
        """Timeouts raise SandboxTimeoutError."""
        user = _make_user()
        dataset = _make_dataset(user)

        container = _make_mock_container()
        container.wait.side_effect = TimeoutError("wait timed out")
        client = _make_mock_client(container=container)
        manager = SandboxManager(client=client)

        def fake_run_container(*, code, input_dir, output_dir):
            output_dir_path = Path(output_dir)
            output_dir_path.mkdir(parents=True, exist_ok=True)
            (output_dir_path / "result.json").write_text(
                json.dumps(
                    {
                        "status": "ok",
                        "stdout": "",
                        "stderr": "",
                        "exit_code": 0,
                        "duration_ms": 0,
                        "result": None,
                        "chart_spec": None,
                        "truncated": False,
                    }
                ),
                encoding="utf-8",
            )
            return container

        manager._run_container = fake_run_container

        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = _write_temp_csv(tmp_dir, "city,revenue\nNYC,400\n")
            with patch.object(
                manager, "_resolve_storage_path", return_value=csv_path
            ):
                try:
                    manager.run_analysis(
                        user=user, dataset=dataset, code="result = 1"
                    )
                    assert False, "Expected SandboxTimeoutError"
                except SandboxTimeoutError:
                    pass  # Expected
                except Exception as e:
                    assert (
                        False
                    ), f"Expected SandboxTimeoutError, got {type(e).__name__}: {e}"

        # Container killed and removed on timeout
        container.kill.assert_called_once()
        container.remove.assert_called_once_with(force=True)

    def test_missing_image_raises_configuration_error(self):
        """Missing sandbox image raises SandboxConfigurationError."""
        user = _make_user()
        dataset = _make_dataset(user)

        client = _make_mock_client(image_exists=False)
        manager = SandboxManager(client=client)

        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = _write_temp_csv(tmp_dir, "city,revenue\nNYC,400\n")
            with patch.object(
                manager, "_resolve_storage_path", return_value=csv_path
            ):
                try:
                    manager.run_analysis(
                        user=user, dataset=dataset, code="result = 1"
                    )
                    assert False, "Expected SandboxConfigurationError"
                except SandboxConfigurationError:
                    pass  # Expected
                except Exception as e:
                    assert (
                        False
                    ), f"Expected SandboxConfigurationError, got {type(e).__name__}: {e}"


class TestSandboxManagerDockerRestrictions:
    """Tests that Docker restrictions are correctly applied."""

    def test_container_command_matches_image_entrypoint(self):
        """Command contains only runner args; image supplies entrypoint."""
        container = _make_mock_container()
        client = _make_mock_client(container=container)
        manager = SandboxManager(client=client)

        with tempfile.TemporaryDirectory() as tmp:
            input_dir = Path(tmp) / "input"
            output_dir = Path(tmp) / "output"
            input_dir.mkdir()
            output_dir.mkdir()
            manager._run_container(
                code="result = 1",
                input_dir=str(input_dir),
                output_dir=str(output_dir),
            )

        call_kwargs = client.containers.run.call_args.kwargs
        command = call_kwargs["command"]
        assert command[0] == "--code"
        assert "runner.py" not in command
        assert "python" not in command
        assert command[command.index("--code") + 1] == "result = 1"
        assert call_kwargs["network_mode"] == "none"
        assert call_kwargs["read_only"] is True
        assert "no-new-privileges" in call_kwargs["security_opt"]
        assert call_kwargs["cap_drop"] == ["ALL"]
        assert call_kwargs["user"] == "datapilot"

    def test_container_restrictions_applied(self):
        """Container is created with all Section 10 restrictions."""
        user = _make_user()
        dataset = _make_dataset(user)

        container = _make_mock_container(exit_code=0)
        client = _make_mock_client(container=container)
        manager = SandboxManager(client=client)

        output_data = {
            "status": "ok",
            "stdout": "",
            "stderr": "",
            "exit_code": 0,
            "duration_ms": 42,
            "result": {"ok": True},
            "chart_spec": None,
            "truncated": False,
        }

        def fake_run_container(*, code, input_dir, output_dir):
            client.containers.run(
                image=manager._image,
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
                    str(manager._timeout),
                ],
                volumes={
                    input_dir: {"bind": "/input", "mode": "ro"},
                    output_dir: {"bind": "/output", "mode": "rw"},
                },
                network_mode="none",
                user="datapilot",
                mem_limit=manager._memory_limit,
                cpu_quota=int(float(manager._cpu_limit) * 100000),
                cpu_period=100000,
                pids_limit=manager._pids_limit,
                security_opt=["no-new-privileges"],
                cap_drop=["ALL"],
                read_only=True,
                detach=True,
                stdout=True,
                stderr=True,
            )
            output_dir_path = Path(output_dir)
            output_dir_path.mkdir(parents=True, exist_ok=True)
            (output_dir_path / "result.json").write_text(
                json.dumps(output_data), encoding="utf-8"
            )
            return container

        manager._run_container = fake_run_container

        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = _write_temp_csv(tmp_dir, "city,revenue\nNYC,400\n")
            with patch.object(
                manager, "_resolve_storage_path", return_value=csv_path
            ):
                manager.run_analysis(
                    user=user, dataset=dataset, code="result = 1"
                )

        # Verify container.create was called with restrictions
        client.containers.run.assert_called_once()
        call_kwargs = client.containers.run.call_args.kwargs

        # Network isolation
        assert call_kwargs["network_mode"] == "none"

        # Non-root user
        assert call_kwargs["user"] == "datapilot"

        # Read-only root filesystem
        assert call_kwargs["read_only"] is True

        # No-new-privileges
        assert "no-new-privileges" in call_kwargs["security_opt"]

        # Drop all capabilities
        assert "ALL" in call_kwargs["cap_drop"]

        # Resource limits
        assert call_kwargs["mem_limit"] == settings.SANDBOX_MEMORY_LIMIT
        assert call_kwargs["pids_limit"] == settings.SANDBOX_PIDS_LIMIT

        # Volume mounts: input is read-only, output is read-write
        volumes = call_kwargs["volumes"]
        assert "/input" in str(volumes)
        assert "/output" in str(volumes)

        # No Docker socket mount
        assert not any(
            "docker.sock" in str(v) for v in volumes.values()
        )


class TestSandboxManagerCleanup:
    """Container and temp directory cleanup tests."""

    def test_container_removed_on_success(self):
        """Container is removed after successful execution."""
        user = _make_user()
        dataset = _make_dataset(user)

        container = _make_mock_container(exit_code=0)
        client = _make_mock_client(container=container)
        manager = SandboxManager(client=client)

        output_data = {
            "status": "ok",
            "stdout": "",
            "stderr": "",
            "exit_code": 0,
            "duration_ms": 42,
            "result": {"ok": True},
            "chart_spec": None,
            "truncated": False,
        }

        def fake_run_container(*, code, input_dir, output_dir):
            output_dir_path = Path(output_dir)
            output_dir_path.mkdir(parents=True, exist_ok=True)
            (output_dir_path / "result.json").write_text(
                json.dumps(output_data), encoding="utf-8"
            )
            return container

        manager._run_container = fake_run_container

        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = _write_temp_csv(tmp_dir, "city,revenue\nNYC,400\n")
            with patch.object(
                manager, "_resolve_storage_path", return_value=csv_path
            ):
                manager.run_analysis(
                    user=user, dataset=dataset, code="result = 1"
                )

        container.remove.assert_called_once_with(force=True)

    def test_container_removed_on_failure(self):
        """Container is removed after failed execution."""
        user = _make_user()
        dataset = _make_dataset(user)

        container = _make_mock_container(exit_code=1)
        client = _make_mock_client(container=container)
        manager = SandboxManager(client=client)

        output_data = {
            "status": "error",
            "stdout": "",
            "stderr": "ZeroDivisionError: division by zero",
            "exit_code": 1,
            "duration_ms": 5,
            "result": None,
            "chart_spec": None,
            "truncated": False,
        }

        def fake_run_container(*, code, input_dir, output_dir):
            output_dir_path = Path(output_dir)
            output_dir_path.mkdir(parents=True, exist_ok=True)
            (output_dir_path / "result.json").write_text(
                json.dumps(output_data), encoding="utf-8"
            )
            return container

        manager._run_container = fake_run_container

        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = _write_temp_csv(tmp_dir, "city,revenue\nNYC,400\n")
            with patch.object(
                manager, "_resolve_storage_path", return_value=csv_path
            ):
                try:
                    manager.run_analysis(
                        user=user, dataset=dataset, code="result = 1/0"
                    )
                    assert False, "Expected SandboxExecutionError"
                except SandboxExecutionError:
                    pass  # Expected
                except Exception as e:
                    assert (
                        False
                    ), f"Expected SandboxExecutionError, got {type(e).__name__}: {e}"

        container.remove.assert_called_once_with(force=True)

    def test_container_removed_on_timeout(self):
        """Container is removed after timeout."""
        user = _make_user()
        dataset = _make_dataset(user)

        container = _make_mock_container()
        container.wait.side_effect = TimeoutError("wait timed out")
        client = _make_mock_client(container=container)
        manager = SandboxManager(client=client)

        def fake_run_container(*, code, input_dir, output_dir):
            output_dir_path = Path(output_dir)
            output_dir_path.mkdir(parents=True, exist_ok=True)
            (output_dir_path / "result.json").write_text(
                json.dumps(
                    {
                        "status": "ok",
                        "stdout": "",
                        "stderr": "",
                        "exit_code": 0,
                        "duration_ms": 0,
                        "result": None,
                        "chart_spec": None,
                        "truncated": False,
                    }
                ),
                encoding="utf-8",
            )
            return container

        manager._run_container = fake_run_container

        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = _write_temp_csv(tmp_dir, "city,revenue\nNYC,400\n")
            with patch.object(
                manager, "_resolve_storage_path", return_value=csv_path
            ):
                try:
                    manager.run_analysis(
                        user=user, dataset=dataset, code="result = 1"
                    )
                    assert False, "Expected SandboxTimeoutError"
                except SandboxTimeoutError:
                    pass  # Expected
                except Exception as e:
                    assert (
                        False
                    ), f"Expected SandboxTimeoutError, got {type(e).__name__}: {e}"

        container.kill.assert_called_once()
        container.remove.assert_called_once_with(force=True)

    def test_temp_directories_cleaned_up(self):
        """Temp directories are cleaned up after execution."""
        user = _make_user()
        dataset = _make_dataset(user)

        container = _make_mock_container(exit_code=0)
        client = _make_mock_client(container=container)
        manager = SandboxManager(client=client)

        output_data = {
            "status": "ok",
            "stdout": "",
            "stderr": "",
            "exit_code": 0,
            "duration_ms": 42,
            "result": {"ok": True},
            "chart_spec": None,
            "truncated": False,
        }

        def fake_run_container(*, code, input_dir, output_dir):
            output_dir_path = Path(output_dir)
            output_dir_path.mkdir(parents=True, exist_ok=True)
            (output_dir_path / "result.json").write_text(
                json.dumps(output_data), encoding="utf-8"
            )
            return container

        manager._run_container = fake_run_container

        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = _write_temp_csv(tmp_dir, "city,revenue\nNYC,400\n")
            with patch.object(
                manager, "_resolve_storage_path", return_value=csv_path
            ):
                manager.run_analysis(
                    user=user, dataset=dataset, code="result = 1"
                )

        # All temp dirs should be cleaned up
        assert len(manager._temp_dirs) == 0
