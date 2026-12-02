"""Trusted sandbox package.

Only the SandboxManager may create and control Docker execution containers.
All container restrictions are enforced in application code -- never from
model output.
"""

from app.services.sandbox.exceptions import (
    SandboxConfigurationError,
    SandboxError,
    SandboxExecutionError,
    SandboxOutputError,
    SandboxTimeoutError,
)
from app.services.sandbox.manager import SandboxManager
from app.services.sandbox.output import SandboxOutput, validate_sandbox_output

__all__ = [
    "SandboxManager",
    "SandboxError",
    "SandboxTimeoutError",
    "SandboxExecutionError",
    "SandboxOutputError",
    "SandboxConfigurationError",
    "SandboxOutput",
    "validate_sandbox_output",
]
