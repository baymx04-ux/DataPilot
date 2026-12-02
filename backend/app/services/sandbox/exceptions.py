"""Exceptions raised by the trusted sandbox manager."""


class SandboxError(Exception):
    """Base exception for sandbox manager errors."""


class SandboxTimeoutError(SandboxError):
    """Raised when a sandbox job exceeds its wall-clock timeout."""


class SandboxExecutionError(SandboxError):
    """Raised when a sandbox job returns a non-zero exit code."""


class SandboxConfigurationError(SandboxError):
    """Raised when the sandbox is misconfigured (e.g. missing image)."""


class SandboxOutputError(SandboxError):
    """Raised when sandbox output fails validation."""
