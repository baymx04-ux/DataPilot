"""Trusted sandbox package.

Only the SandboxManager may create and control Docker execution containers.
All container restrictions are enforced in application code -- never from
model output.
"""

from app.services.sandbox.exceptions import (
    SandboxError,
    SandboxTimeoutError,
    SandboxExecutionError,
    SandboxConfigurationError,
)
from app.services.sandbox.manager import SandboxManager

__all__ = [
    "SandboxManager",
    "SandboxError",
    "SandboxTimeoutError",
    "SandboxExecutionError",
    "SandboxConfigurationError",
]
