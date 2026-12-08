"""In-memory sliding-window rate limiter for authentication endpoints."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window rate limiter keyed by client/account identifiers."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check_and_record(
        self,
        keys: list[str],
        *,
        max_attempts: int,
        window_seconds: int,
    ) -> tuple[bool, int]:
        """Check whether all keys are within rate limits and record this attempt.

        Returns `(allowed, retry_after_seconds)`.
        """
        now = time.monotonic()
        cutoff = now - window_seconds

        with self._lock:
            for key in keys:
                bucket = self._buckets[key]
                while bucket and bucket[0] <= cutoff:
                    bucket.popleft()
                if len(bucket) >= max_attempts:
                    retry_after = max(1, int(bucket[0] + window_seconds - now) + 1)
                    return False, retry_after

            for key in keys:
                self._buckets[key].append(now)
            return True, 0

    def reset(self) -> None:
        """Clear all tracked rate-limit windows (for testing)."""
        with self._lock:
            self._buckets.clear()


login_rate_limiter = SlidingWindowRateLimiter()
