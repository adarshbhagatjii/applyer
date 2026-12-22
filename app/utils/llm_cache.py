"""Small in-memory cache for expensive extraction and matching calls."""

import hashlib
import time
from typing import Any


class TTLCache:
    def __init__(self, ttl_seconds: int = 1800, max_entries: int = 128) -> None:
        self._ttl_seconds = ttl_seconds
        self._max_entries = max_entries
        self._items: dict[str, tuple[float, Any]] = {}

    @staticmethod
    def key(payload: str) -> str:
        return hashlib.sha256(payload.strip().encode("utf-8")).hexdigest()

    def get(self, key: str) -> Any | None:
        item = self._items.get(key)
        if item is None:
            return None
        expires_at, value = item
        if expires_at < time.monotonic():
            self._items.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        if len(self._items) >= self._max_entries:
            oldest = min(self._items, key=lambda item: self._items[item][0])
            self._items.pop(oldest, None)
        self._items[key] = (time.monotonic() + self._ttl_seconds, value)


extraction_cache = TTLCache()
matching_cache = TTLCache()
