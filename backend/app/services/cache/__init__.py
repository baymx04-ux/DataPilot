"""Cache service package for DataPilot.

Provides safe, PostgreSQL-backed caching of analysis results. Cache entries
are scoped to a specific user, dataset, and analysis context, and are never
shared across users or datasets.

Only successful, fully-verified results are cached. Failures, rejections,
clarifications, and incomplete verification results are never cached.
"""

from app.services.cache.service import CacheService, CacheMissReason

__all__ = [
    "CacheService",
    "CacheMissReason",
]
