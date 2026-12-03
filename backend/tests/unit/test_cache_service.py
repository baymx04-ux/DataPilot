"""Unit tests for the CacheService.

Tests cover:
- Cache miss when disabled
- Cache miss when no entry exists
- Cache hit with verified result
- Cache miss on expired entry
- Cache miss on incomplete verification
- User isolation (different users don't share cache)
- Dataset isolation (different datasets don't share cache)
- Cache key changes when inputs change
- Invalidation for dataset
- Expired entry cleanup
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from app.core.config import settings
from app.database.models.cache_entry import CacheEntry
from app.database.models.dataset import Dataset
from app.database.models.user import User
from app.services.cache.service import CacheService, CacheMissReason


def _make_user(user_id=None, email="user@example.com") -> User:
    return User(
        id=user_id or __import__("uuid").uuid4(),
        email=email,
        password_hash="hashed_password",
        is_active=True,
    )


def _make_dataset(user, sha256=None, storage_key=None) -> Dataset:
    return Dataset(
        id=__import__("uuid").uuid4(),
        user_id=user.id,
        name="test.csv",
        storage_key=storage_key or str(__import__("uuid").uuid4()) + ".csv",
        original_filename="test.csv",
        content_type="text/csv",
        file_size_bytes=100,
        row_count=10,
        column_count=3,
        status="uploaded",
        sha256=sha256,
        schema_json={"name": "text", "age": "integer"},
        profile_json={},
    )


def _make_db() -> MagicMock:
    """Create a MagicMock db session that supports query/filter/first/add/commit/refresh."""
    return MagicMock()


def _make_cache_entry(
    user, dataset, cache_key="test-key", verification_status="verified", expired=False
) -> CacheEntry:
    expires_at = datetime.now(timezone.utc) - timedelta(seconds=1) if expired else datetime.now(timezone.utc) + timedelta(seconds=86400)
    return CacheEntry(
        id=__import__("uuid").uuid4(),
        user_id=user.id,
        dataset_id=dataset.id,
        cache_key=cache_key,
        question_hash="q-hash",
        dataset_version_hash="d-hash",
        schema_version=None,
        prompt_version="v1",
        model_id="gemini-model",
        policy_version="v1",
        answer_json='{"answer": "cached result", "verification_status": "verified"}',
        verification_status=verification_status,
        hit_count=0,
        expires_at=expires_at,
    )


class TestCacheServiceDisabled:
    """When caching is disabled, all lookups miss."""

    def test_get_returns_disabled_reason(self):
        user = _make_user()
        dataset = _make_dataset(user)
        db = _make_db()

        # Temporarily disable cache
        original = settings.CACHE_ENABLED
        settings.CACHE_ENABLED = False
        try:
            service = CacheService(db=db)
            answer, reason = service.get(user=user, dataset=dataset, question="What is X?")
            assert answer is None
            assert reason == CacheMissReason.DISABLED
        finally:
            settings.CACHE_ENABLED = original

    def test_set_returns_none_when_disabled(self):
        user = _make_user()
        dataset = _make_dataset(user)
        db = _make_db()

        original = settings.CACHE_ENABLED
        settings.CACHE_ENABLED = False
        try:
            service = CacheService(db=db)
            result = service.set(
                user=user, dataset=dataset, question="Q",
                answer={"answer": "x"}, verification_status="verified",
            )
            assert result is None
        finally:
            settings.CACHE_ENABLED = original


class TestCacheServiceMiss:
    """Cache misses for various reasons."""

    def test_get_not_found(self):
        user = _make_user()
        dataset = _make_dataset(user)
        db = _make_db()
        db.query.return_value.filter.return_value.first.return_value = None

        service = CacheService(db=db)
        answer, reason = service.get(user=user, dataset=dataset, question="Q")
        assert answer is None
        assert reason == CacheMissReason.NOT_FOUND

    def test_get_expired(self):
        user = _make_user()
        dataset = _make_dataset(user)
        db = _make_db()
        entry = _make_cache_entry(user, dataset, expired=True)
        db.query.return_value.filter.return_value.first.return_value = entry

        service = CacheService(db=db)
        answer, reason = service.get(user=user, dataset=dataset, question="Q")
        assert answer is None
        assert reason == CacheMissReason.EXPIRED

    def test_get_incomplete_verification(self):
        user = _make_user()
        dataset = _make_dataset(user)
        db = _make_db()
        entry = _make_cache_entry(user, dataset, verification_status="mismatch")
        db.query.return_value.filter.return_value.first.return_value = entry

        service = CacheService(db=db)
        answer, reason = service.get(user=user, dataset=dataset, question="Q")
        assert answer is None
        assert reason == CacheMissReason.INCOMPLETE_VERIFICATION


class TestCacheServiceHit:
    """Cache hits return the stored answer."""

    def test_get_verified_hit(self):
        user = _make_user()
        dataset = _make_dataset(user)
        db = _make_db()
        entry = _make_cache_entry(user, dataset, verification_status="verified")
        db.query.return_value.filter.return_value.first.return_value = entry

        service = CacheService(db=db)
        answer, reason = service.get(user=user, dataset=dataset, question="Q")
        assert answer is not None
        assert answer["answer"] == "cached result"
        assert reason is None
        # Hit count should be incremented
        assert entry.hit_count == 1
        db.commit.assert_called()


class TestCacheServiceIsolation:
    """Cache entries are scoped to user and dataset."""

    def test_user_isolation(self):
        """Different users should not share cache entries."""
        user1 = _make_user(email="user1@example.com")
        user2 = _make_user(email="user2@example.com")
        dataset = _make_dataset(user1)
        db = _make_db()

        service = CacheService(db=db)
        # Compute keys for both users
        key1 = CacheEntry.compute_cache_key(
            user_id=user1.id, dataset_id=dataset.id, question="Q",
            dataset_version_hash="hash", schema_version=None,
            prompt_version="v1", model_id="gemini", policy_version="v1",
        )
        key2 = CacheEntry.compute_cache_key(
            user_id=user2.id, dataset_id=dataset.id, question="Q",
            dataset_version_hash="hash", schema_version=None,
            prompt_version="v1", model_id="gemini", policy_version="v1",
        )
        assert key1 != key2

    def test_dataset_isolation(self):
        """Different datasets should not share cache entries."""
        user = _make_user()
        ds1 = _make_dataset(user, storage_key="ds1.csv")
        ds2 = _make_dataset(user, storage_key="ds2.csv")
        db = _make_db()

        service = CacheService(db=db)
        key1 = CacheEntry.compute_cache_key(
            user_id=user.id, dataset_id=ds1.id, question="Q",
            dataset_version_hash="hash", schema_version=None,
            prompt_version="v1", model_id="gemini", policy_version="v1",
        )
        key2 = CacheEntry.compute_cache_key(
            user_id=user.id, dataset_id=ds2.id, question="Q",
            dataset_version_hash="hash", schema_version=None,
            prompt_version="v1", model_id="gemini", policy_version="v1",
        )
        assert key1 != key2


class TestCacheServiceKeyComponents:
    """Cache keys must change when any input component changes."""

    def test_question_change_changes_key(self):
        user = _make_user()
        dataset = _make_dataset(user)
        key_a = CacheEntry.compute_cache_key(
            user_id=user.id, dataset_id=dataset.id, question="What is revenue?",
            dataset_version_hash="hash", schema_version=None,
            prompt_version="v1", model_id="gemini", policy_version="v1",
        )
        key_b = CacheEntry.compute_cache_key(
            user_id=user.id, dataset_id=dataset.id, question="What is profit?",
            dataset_version_hash="hash", schema_version=None,
            prompt_version="v1", model_id="gemini", policy_version="v1",
        )
        assert key_a != key_b

    def test_model_change_changes_key(self):
        user = _make_user()
        dataset = _make_dataset(user)
        key_a = CacheEntry.compute_cache_key(
            user_id=user.id, dataset_id=dataset.id, question="Q",
            dataset_version_hash="hash", schema_version=None,
            prompt_version="v1", model_id="model-a", policy_version="v1",
        )
        key_b = CacheEntry.compute_cache_key(
            user_id=user.id, dataset_id=dataset.id, question="Q",
            dataset_version_hash="hash", schema_version=None,
            prompt_version="v1", model_id="model-b", policy_version="v1",
        )
        assert key_a != key_b

    def test_policy_change_changes_key(self):
        user = _make_user()
        dataset = _make_dataset(user)
        key_a = CacheEntry.compute_cache_key(
            user_id=user.id, dataset_id=dataset.id, question="Q",
            dataset_version_hash="hash", schema_version=None,
            prompt_version="v1", model_id="gemini", policy_version="v1",
        )
        key_b = CacheEntry.compute_cache_key(
            user_id=user.id, dataset_id=dataset.id, question="Q",
            dataset_version_hash="hash", schema_version=None,
            prompt_version="v1", model_id="gemini", policy_version="v2",
        )
        assert key_a != key_b


class TestCacheServiceSet:
    """Storing cache entries."""

    def test_set_creates_entry(self):
        user = _make_user()
        dataset = _make_dataset(user, sha256="abc123")
        db = _make_db()
        db.query.return_value.filter.return_value.first.return_value = None  # no existing entry

        service = CacheService(db=db)
        entry = service.set(
            user=user, dataset=dataset, question="What is X?",
            answer={"answer": "result", "verification_status": "verified"},
            verification_status="verified",
        )
        assert entry is not None
        assert entry.user_id == user.id
        assert entry.dataset_id == dataset.id
        assert entry.verification_status == "verified"
        db.add.assert_called()
        db.commit.assert_called()
        db.refresh.assert_called_with(entry)


class TestCacheServiceInvalidate:
    """Invalidating cache entries."""

    def test_invalidate_for_dataset(self):
        user = _make_user()
        dataset = _make_dataset(user)
        db = _make_db()
        db.query.return_value.filter.return_value.delete.return_value = 3

        service = CacheService(db=db)
        count = service.invalidate_for_dataset(
            user_id=str(user.id), dataset_id=str(dataset.id),
        )
        assert count == 3
        db.commit.assert_called()


class TestCacheServiceCleanup:
    """Cleaning up expired entries."""

    def test_cleanup_expired(self):
        db = _make_db()
        db.query.return_value.filter.return_value.delete.return_value = 5

        service = CacheService(db=db)
        count = service.cleanup_expired()
        assert count == 5
        db.commit.assert_called()
