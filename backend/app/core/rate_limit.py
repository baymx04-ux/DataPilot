"""Simple in-memory rate limiter for auth endpoints.

Tracks request timestamps per identifier (e.g. IP or email) and enforces
a maximum number of requests within a time window. Not shared across
processes — sufficient for a single-process local MVP.
"""

import time
from collections import defaultdict
from threading import Lock


class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._timestamps: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def is_allowed(self, identifier: str) -> bool:
        """Return True if the request is allowed, False if rate limited."""
        now = time.time()
        with self._lock:
            window_start = now - self.window_seconds
            timestamps = [
                ts for ts in self._timestamps[identifier] if ts > window_start
            ]
            if len(timestamps) >= self.max_requests:
                return False
            timestamps.append(now)
            self._timestamps[identifier] = timestamps
            return True

    def reset(self) -> None:
        """Clear all rate-limit records (for testing)."""
        with self._lock:
            self._timestamps.clear()


# 5 login/register attempts per minute per identifier
auth_rate_limiter = RateLimiter(max_requests=5, window_seconds=60)
