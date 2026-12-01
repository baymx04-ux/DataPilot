"""Prompt template registry for versioned system/user prompts."""

from __future__ import annotations

from pathlib import Path

_PROMPTS_DIR = Path(__file__).resolve().parent


def load_template(
    version: str, name: str, subdir: str = "planning"
) -> str:
    """Load a prompt template by version and file name.

    Templates live under ``prompts/<subdir>/<version>/<name>`` relative to
    this module. Reading from disk keeps templates versioned in source
    control and allows independent review/editing without code changes.
    """
    path = _PROMPTS_DIR / subdir / version / name
    if not path.is_file():
        raise FileNotFoundError(f"Prompt template not found: {path}")
    return path.read_text(encoding="utf-8")
