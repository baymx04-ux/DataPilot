"""Cache entry model for safe PostgreSQL-backed analysis caching."""

import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import settings
from app.database.base import Base


class CacheEntry(Base):
    """A cached analysis result scoped to a specific user, dataset, and
    analysis context.

    Cache keys are never shared across users or datasets. Entries expire
    after CACHE_TTL_SECONDS and are never written for failures,
    rejections, clarifications, or incomplete verification results.
    """

    __tablename__ = "cache_entries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Hashed composite cache key for fast lookup
    cache_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    # Component hashes for auditability and cache-busting
    question_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    dataset_version_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    prompt_version: Mapped[str] = mapped_column(String(100), nullable=False)
    model_id: Mapped[str] = mapped_column(String(100), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(100), nullable=False)
    # Cached answer payload (JSON)
    answer_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verification_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    hit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    user: Mapped["User"] = relationship("User")
    dataset: Mapped["Dataset"] = relationship("Dataset")

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<CacheEntry id={self.id} key={self.cache_key[:8]}...>"

    @staticmethod
    def compute_cache_key(
        *,
        user_id: uuid.UUID,
        dataset_id: uuid.UUID,
        question: str,
        dataset_version_hash: str,
        schema_version: Optional[str],
        prompt_version: str,
        model_id: str,
        policy_version: str,
    ) -> str:
        """Compute a deterministic, scoped cache key.

        The key incorporates all context components so that changes to
        any input (user, dataset, question, schema, prompt, model, policy)
        produce a different cache key and thus a cache miss.
        """
        components = [
            str(user_id),
            str(dataset_id),
            hashlib.sha256(question.strip().lower().encode("utf-8")).hexdigest(),
            dataset_version_hash,
            schema_version or "",
            prompt_version,
            model_id,
            policy_version,
        ]
        payload = "|".join(components)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    @staticmethod
    def compute_dataset_version_hash(dataset_sha256: Optional[str]) -> str:
        """Compute a stable version hash for a dataset from its content hash."""
        if not dataset_sha256:
            return hashlib.sha256(b"no-dataset-hash").hexdigest()
        return dataset_sha256

    @staticmethod
    def compute_question_hash(question: str) -> str:
        """Compute a normalized hash of the user question."""
        return hashlib.sha256(question.strip().lower().encode("utf-8")).hexdigest()

    def is_expired(self) -> bool:
        """Check whether this cache entry has expired."""
        return datetime.now(timezone.utc) > self.expires_at
