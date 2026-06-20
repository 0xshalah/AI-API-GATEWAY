"""Simple in-memory per-key sliding-window rate limiter (60s window)."""
from __future__ import annotations

import os
import time
from collections import deque
from threading import Lock


class RateLimiter:
    def __init__(self):
        self._lock = Lock()
        self._buckets: dict[str, deque[float]] = {}

    def check(self, key_id: str) -> tuple[bool, int, int]:
        limit = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "60"))
        window = 60.0
        now = time.time()
        with self._lock:
            bucket = self._buckets.setdefault(key_id, deque())
            while bucket and now - bucket[0] > window:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = int(window - (now - bucket[0])) + 1
                return False, limit, retry_after
            bucket.append(now)
            return True, limit, 0


rate_limiter = RateLimiter()
