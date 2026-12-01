"""Verification result model."""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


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
    primary_value_json: Mapped[Optional[dict]] = mapped_column(Text, nullable=True)
    independent_value_json: Mapped[Optional[dict]] = mapped_column(Text, nullable=True)
    comparison_status: Mapped[str] = mapped_column(String(50), nullable=False)
    tolerance_json: Mapped[Optional[dict]] = mapped_column(Text, nullable=True)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    analysis_run: Mapped["AnalysisRun"] = relationship(
        "AnalysisRun", back_populates="verification_results"
    )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<VerificationResult id={self.id} status={self.comparison_status}>"
