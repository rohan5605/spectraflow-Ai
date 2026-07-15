"""
Minimal bounded in-memory cache for idempotent, repeatable operations (e.g.
"what's the answer to this exact SOP question" or "translate this exact
phrase"). Deliberately NOT a blanket @lru_cache on every AI call: caching
is scoped only to operations that are safe to reuse verbatim, and only
successful results are cached (a transient AI failure is never "stuck"
cached as a permanent failure).

Single-process, in-memory -- fine for this deployment's scale. A
multi-instance production deployment would swap the dict for Redis behind
this same get/set interface without touching any call site.
"""
from collections import OrderedDict
from typing import Any, Optional


class BoundedCache:
    def __init__(self, max_size: int = 256):
        self._max_size = max_size
        self._store: OrderedDict[str, Any] = OrderedDict()

    def get(self, key: str) -> Optional[Any]:
        if key not in self._store:
            return None
        self._store.move_to_end(key)  # LRU touch
        return self._store[key]

    def set(self, key: str, value: Any) -> None:
        if value is None:
            return  # never cache a failure/empty result
        self._store[key] = value
        self._store.move_to_end(key)
        if len(self._store) > self._max_size:
            self._store.popitem(last=False)  # evict least-recently-used

    def __len__(self) -> int:
        return len(self._store)
