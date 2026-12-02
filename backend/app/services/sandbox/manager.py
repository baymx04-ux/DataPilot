"""Trusted sandbox manager.

Only this component may create and control Docker execution containers.
All container restrictions are enforced here in application code -- never
from model output.

Security restrictions enforced (IMPLEMENTATION_PLAN.md Section 10,
PROMPTS.md Prompt 21):
- Network mode: none (no network access)
- Non-root user (datapilot)
- Read-only root filesystem
- Read-only job-specific dataset input mount
- Dedicated bounded writable output mount
- Memory limit
- CPU quota/limit
- PID limit
- Wall-clock timeout enforced by the host-side manager
- Bounded stdout/stderr
- Drop all Linux capabilities
- no-new-privileges
- Seccomp profile (restrictive syscall filter)
- AppArmor profile where available
- No privileged mode
- No host PID, IPC, or network namespace
- No host directory mounts other than input/output
- No environment secrets
- No package installation at runtime
- Automatic container removal

The model never supplies Docker options, host paths, or container settings.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Any

import docker
from docker.models.containers import Container

from app.core.config import settings
from app.database.models.dataset import Dataset
from app.database.models.user import User
from app.services.sandbox.exceptions import (
    SandboxConfigurationError,
    SandboxError,
    SandboxExecutionError,
    SandboxOutputError,
    SandboxTimeoutError,
)
from app.services.sandbox.output import validate_sandbox_output

logger = logging.getLogger(__name__)

# Path to the seccomp profile bundled with the sandbox image.
_SECCOMP_PROFILE_NAME = "seccomp-profile.json"
_APPARMOR_PROFILE = "docker-default"


class SandboxManagerError(Exception):
    """Base exception for sandbox manager errors."""


class SandboxTimeoutError(SandboxManagerError):
    """Raised when a sandbox job exceeds its wall-clock timeout."""


class SandboxExecutionError(SandboxManagerError):
    """Raised when a sandbox job returns a non-zero exit code."""


class SandboxConfigurationError(SandboxManagerError):
    """Raised when the sandbox is misconfigured (e.g. missing image)."""


class SandboxManager:
    """Trusted sandbox manager for executing generated analysis code.

    Only this class may create and control Docker execution containers.
    All container restrictions are enforced here in application code --
    never from model output.

    Args:
        client: An optional Docker client (injected; easily mocked in tests).
    """

    def __init__(self, client: Any | None = None) -> None:
        if client is not None:
            self._client = client
        else:
            self._client = docker.from_env()
        self._image = settings.SANDBOX_IMAGE
        self._timeout = settings.SANDBOX_TIMEOUT_SECONDS
        self._memory_limit = settings.SANDBOX_MEMORY_LIMIT
        self._cpu_limit = settings.SANDBOX_CPU_LIMIT
        self._pids_limit = settings.SANDBOX_PIDS_LIMIT
        self._temp_dirs: list[str] = []

    def run_analysis(
        self,
        *,
        user: User,
        dataset: Dataset,
        code: str,
    ) -> dict[str, Any]:
        """Execute generated analysis code in a restricted sandbox.

        This is the only entry point for running code in the sandbox.
        Ownership is enforced: the dataset must belong to the user and
        must not be deleted.

        Args:
            user: The authenticated user (ownership enforced).
            dataset: The dataset to analyze (ownership enforced).
            code: The generated Python code to execute.

        Returns:
            The parsed sandbox output dict with keys: status, stdout,
            stderr, exit_code, duration_ms, result, chart_spec, truncated.

        Raises:
            SandboxManagerError: If the job cannot be run.
            SandboxTimeoutError: If the job exceeds its wall-clock timeout.
            SandboxExecutionError: If the job returns non-zero exit code.
        """
        # Enforce ownership: dataset must belong to the user
        if dataset.user_id != user.id:
            raise SandboxError(
                "Dataset does not belong to the authenticated user"
            )
        if dataset.deleted_at is not None:
            raise SandboxError("Dataset is deleted")

        # Validate code is non-empty
        if not code or not code.strip():
            raise SandboxError("Generated code is empty")

        # Stage the input file in a job-specific temp directory
        job_id = str(uuid.uuid4())
        temp_dir = tempfile.mkdtemp(prefix=f"datapilot-sandbox-{job_id}-")
        self._temp_dirs.append(temp_dir)

        input_dir = Path(temp_dir) / "input"
        output_dir = Path(temp_dir) / "output"
        input_dir.mkdir(parents=True, exist_ok=True)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Copy the dataset file to the staging directory.
        # Never mount the user's original storage location directly.
        src_path = self._resolve_storage_path(dataset.storage_key)
        input_csv = input_dir / "data.csv"
        shutil.copy2(src_path, input_csv)

        # Make input read-only so generated code cannot modify it
        input_csv.chmod(0o444)

        container: Container | None = None
        try:
            container = self._run_container(
                code=code,
                input_dir=str(input_dir),
                output_dir=str(output_dir),
            )

            # Wait with wall-clock timeout enforced by the host
            try:
                wait_result = container.wait(timeout=self._timeout)
            except Exception:
                # Timeout or wait failure -- kill the container
                try:
                    container.kill()
                except Exception:
                    pass
                raise SandboxTimeoutError(
                    f"Sandbox job exceeded {self._timeout}s timeout"
                )

            exit_code = int(wait_result.get("StatusCode", 1))

            # Read the output file from the bind-mounted output directory
            output_file = output_dir / "result.json"
            if not output_file.exists():
                logs = self._get_container_logs(container)
                raise SandboxExecutionError(
                    f"Sandbox did not produce output. Exit code: {exit_code}. "
                    f"Logs: {logs[:500]}"
                )

            with open(output_file, "r", encoding="utf-8") as fh:
                raw_output = json.load(fh)

            try:
                output = validate_sandbox_output(raw_output)
            except SandboxOutputError as exc:
                raise SandboxExecutionError(
                    f"Sandbox output validation failed: {exc}"
                )

            if exit_code != 0:
                raise SandboxExecutionError(
                    f"Sandbox job failed with exit code {exit_code}: "
                    f"{output.stderr[:500]}"
                )

            return output.model_dump()

        finally:
            # Always remove the container in a finally-style cleanup path
            if container is not None:
                try:
                    container.remove(force=True)
                except Exception:
                    logger.debug(
                        "Failed to remove container %s", container.id
                    )
            # Clean up temp directories after success, exception, or timeout
            self._cleanup_temp_dirs()

    def _run_container(
        self,
        *,
        code: str,
        input_dir: str,
        output_dir: str,
    ) -> Container:
        """Create and start a Docker container with all Section 10
        restrictions enforced in application code.

        Never accepts model-supplied host paths, Docker options, or
        container settings. All values come from settings or are
        derived from trusted application state.
        """
        # Verify the image exists locally
        try:
            self._client.images.get(self._image)
        except Exception:
            raise SandboxConfigurationError(
                f"Sandbox image '{self._image}' not found locally. "
                f"Build it with: docker build -t {self._image} -f "
                f"sandbox/Dockerfile sandbox/"
            )

        # CPU quota in microseconds per 100ms period
        cpu_quota = int(float(self._cpu_limit) * 100000)

        return self._client.containers.run(
            image=self._image,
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
                str(self._timeout),
            ],
            # Volume mounts: only input and output directories
            volumes={
                input_dir: {"bind": "/input", "mode": "ro"},
                output_dir: {"bind": "/output", "mode": "rw"},
            },
            # Network isolation
            network_mode="none",
            # Non-root execution
            user="datapilot",
            # Resource limits
            mem_limit=self._memory_limit,
            cpu_quota=cpu_quota,
            cpu_period=100000,
            pids_limit=self._pids_limit,
            # Security restrictions
            security_opt=[
                "no-new-privileges",
                f"seccomp={_SECCOMP_PROFILE_NAME}",
                f"apparmor={_APPARMOR_PROFILE}",
            ],
            cap_drop=["ALL"],
            read_only=True,
            # Detached so we can enforce our own timeout
            detach=True,
            stdout=True,
            stderr=True,
            # Do NOT auto-remove: we remove explicitly in finally for
            # deterministic cleanup on all paths
        )

    def _resolve_storage_path(self, storage_key: str) -> str:
        """Resolve the safe storage path for a dataset file.

        Prevents path traversal by ensuring the resolved path stays
        within the configured upload directory.
        """
        upload_root = Path(settings.UPLOAD_DIR).resolve()
        if "/" in storage_key or "\\" in storage_key or ".." in storage_key:
            raise SandboxManagerError("Invalid storage key")
        target = (upload_root / storage_key).resolve()
        if not str(target).startswith(str(upload_root) + os.sep):
            raise SandboxManagerError("Invalid storage path")
        if not target.exists():
            raise SandboxManagerError("Dataset file not found")
        return str(target)

    def _get_container_logs(self, container: Container) -> str:
        """Safely retrieve container logs for debugging."""
        try:
            return container.logs().decode("utf-8", errors="replace")
        except Exception:
            return ""

    def _cleanup_temp_dirs(self) -> None:
        """Clean up all staged temp directories."""
        for temp_dir in self._temp_dirs:
            try:
                shutil.rmtree(temp_dir, ignore_errors=True)
            except Exception:
                pass
        self._temp_dirs.clear()

    def close(self) -> None:
        """Clean up resources."""
        self._cleanup_temp_dirs()
        try:
            self._client.close()
        except Exception:
            pass

    def __enter__(self) -> "SandboxManager":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
