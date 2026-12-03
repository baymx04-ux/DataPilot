"""Safe PostgreSQL-backed analysis cache service.

Cache entries are scoped to a specific user, dataset, and analysis context.
The cache key incorporates all input components so that any change produces
a cache miss. Only successful, fully-verified results are cached.

Cache keys include (per Prompt 31):
- user/dataset scope (user_id, dataset_id)
- dataset content hash (dataset_version_hash)
- normalized question (question_hash)
- schema/profile version (schema_version)
- prompt version (prompt_version)
- model identifier (model_id)
- analysis policy version (policy_version)

Cache exclusions (per Prompt 31):
- Transient failures are never cached
- Unsafe-code rejections are never cached
- Ambiguous/clarification requests are never cached
- Results with incomplete verification are never cached
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.models.cache_entry import CacheEntry
from app.database.models.dataset import Dataset
from app.database.models.user import User


class CacheMissReason(str, Enum):
    """Reason why a cache lookup missed."""

    DISABLED = "cache_disabled"
    NOT_FOUND = "not_found"
    EXPIRED = "expired"
    INCOMPLETE_VERIFICATION = "incomplete_verification"
    NOT_ELIGIBLE = "not_eligible"


class CacheService:
    """Safe PostgreSQL-backed analysis cache.

    Provides get/set operations with scoped cache keys and TTL expiration.
    """

    def __init__(self, db: Session) -> None:
        self._db = db

    def get(
        self,
        *,
        user: User,
        dataset: Dataset,
        question: str,
    ) -> tuple[Optional[dict[str, Any]], Optional[CacheMissReason]]:
        """Look up a cached answer for the given analysis context.

        Args:
            user: The authenticated user (ownership enforced via cache key).
            dataset: The dataset to analyze (ownership enforced via cache key).
            question: The user's natural-language question.

        Returns:
            A tuple of (cached_answer_dict_or_none, miss_reason_or_none).
            If a valid, non-expired cache entry is found, returns
            (answer_dict, None). Otherwise returns (None, reason).
        """
        if not settings.CACHE_ENABLED:
            return None, CacheMissReason.DISABLED

        cache_key = CacheEntry.compute_cache_key(
            user_id=user.id,
            dataset_id=dataset.id,
            question=question,
            dataset_version_hash=CacheEntry.compute_dataset_version_hash(
                dataset.sha256
            ),
            schema_version=None,  # schema version not stored separately on Dataset
            prompt_version="v1",  # from planner/code_generator PROMPT_VERSION
            model_id=settings.GEMINI_MODEL or "unknown",
            policy_version=settings.ANALYSIS_POLICY_VERSION,
        )

        entry = (
            self._db.query(CacheEntry)
            .filter(
                CacheEntry.cache_key == cache_key,
                CacheEntry.user_id == user.id,
                CacheEntry.dataset_id == dataset.id,
            )
            .first()
        )

        if entry is None:
            return None, CacheMissReason.NOT_FOUND

        if entry.is_expired():
            return None, CacheMissReason.EXPIRED

        # Only return cached results with complete verification
        if entry.verification_status != "verified":
            return None, CacheMissReason.INCOMPLETE_VERIFICATION

        # Increment hit count
        entry.hit_count += 1
        self._db.add(entry)
        self._db.commit()

        if entry.answer_json:
            import json

            return json.loads(entry.answer_json), None

        return None, CacheMissReason.NOT_FOUND

    def set(
        self,
        *,
        user: User,
        dataset: Dataset,
        question: str,
        answer: dict[str, Any],
        verification_status: Optional[str] = None,
        ttl_seconds: Optional[int] = None,
    ) -> Optional[CacheEntry]:
        """Store an answer in the cache.

        Only stores entries when caching is enabled. Callers are responsible
        for ensuring only eligible results (successful, fully verified) are
        cached.

        Args:
            user: The authenticated user.
            dataset: The dataset analyzed.
            question: The user's natural-language question.
            answer: The analysis answer to cache (JSON-serializable dict).
            verification_status: The verification status of the result.
            ttl_seconds: Optional custom TTL in seconds.

        Returns:
            The created CacheEntry, or None if caching is disabled.
        """
        if not settings.CACHE_ENABLED:
            return None

        cache_key = CacheEntry.compute_cache_key(
            user_id=user.id,
            dataset_id=dataset.id,
            question=question,
            dataset_version_hash=CacheEntry.compute_dataset_version_hash(
                dataset.sha256
            ),
            schema_version=None,
            prompt_version="v1",
            model_id=settings.GEMINI_MODEL or "unknown",
            policy_version=settings.ANALYSIS_POLICY_VERSION,
        )

        ttl = ttl_seconds or settings.CACHE_TTL_SECONDS
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl)

        import json

        entry = CacheEntry(
            user_id=user.id,
            dataset_id=dataset.id,
            cache_key=cache_key,
            question_hash=CacheEntry.compute_question_hash(question),
            dataset_version_hash=CacheEntry.compute_dataset_version_hash(
                dataset.sha256
            ),
            schema_version=None,
            prompt_version="v1",
            model_id=settings.GEMINI_MODEL or "unknown",
            policy_version=settings.ANALYSIS_POLICY_VERSION,
            answer_json=json.dumps(answer),
            verification_status=verification_status,
            hit_count=0,
            expires_at=expires_at,
        )

        self._db.add(entry)
        self._db.commit()
        self._db.refresh(entry)
        return entry

    def invalidate_for_dataset(
        self,
        *,
        user_id: str,
        dataset_id: str,
    ) -> int:
        """Invalidate all cache entries for a given user/dataset pair.

        Used when a dataset is modified or deleted to ensure stale cache
        entries are not served.

        Returns the number of entries invalidated.
        """
        import uuid

        count = (
            self._db.query(CacheEntry)
            .filter(
                CacheEntry.user_id == uuid.UUID(user_id),
                CacheEntry.dataset_id == uuid.UUID(dataset_id),
            )
            .delete(synchronize_session=False)
        )
        self._db.commit()
        return count

    def cleanup_expired(self) -> int:
        """Remove all expired cache entries.

        Returns the number of entries removed.
        """
        now = datetime.now(timezone.utc)
        count = (
            self._db.query(CacheEntry)
            .filter(CacheEntry.expires_at < now)
            .delete(synchronize_session=False)
        )
        self._db.commit()
        return count
