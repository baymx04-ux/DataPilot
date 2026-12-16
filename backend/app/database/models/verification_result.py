"""Verification result model."""

import json
import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text, TypeDecorator, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class JSONText(TypeDecorator):
    """Store JSON-serializable values in a TEXT column.

    The initial migration declares the verification JSON fields as TEXT.
    This type consistently serializes Python values to JSON on write and
    parses them back on read, so callers can pass dicts, lists or scalars.
    """

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Any) -> Optional[str]:
        if value is None:
            return None
        if isinstance(value, str):
            # Already-serialized JSON text is stored as-is.
            try:
                json.loads(value)
            except (TypeError, ValueError):
                return json.dumps(value)
            return value
        return json.dumps(value)

    def process_result_value(self, value: Any, dialect: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str):
            try:
                return json.loads(value)
            except (TypeError, ValueError):
                return value
        return value


class VerificationResult(Base):
    __tablename__ = "verification_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    metric_name: Mapped[str] = mapped_column(String(255), nullable=False)
    primary_method: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    independent_method: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    primary_value_json: Mapped[Optional[Any]] = mapped_column(
        JSONText, nullable=True
    )
    independent_value_json: Mapped[Optional[Any]] = mapped_column(
        JSONText, nullable=True
    )
    comparison_status: Mapped[str] = mapped_column(String(50), nullable=False)
    tolerance_json: Mapped[Optional[Any]] = mapped_column(
        JSONText, nullable=True
    )
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    analysis_run: Mapped["AnalysisRun"] = relationship(
        "AnalysisRun", back_populates="verification_results"
    )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<VerificationResult id={self.id} status={self.comparison_status}>"
