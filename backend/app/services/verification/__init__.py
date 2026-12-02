"""Verification service package.

Only the VerificationService may perform independent verification of
analysis results using DuckDB.
"""

from app.services.verification.exceptions import VerificationError
from app.services.verification.service import VerificationResult, VerificationService

__all__ = [
    "VerificationResult",
    "VerificationService",
    "VerificationError",
]
