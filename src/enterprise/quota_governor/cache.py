from collections import OrderedDict
from typing import Optional, Tuple


class BoundedBucketStore:
    """LRU-evicting bucket cache keeping active session memory strictly bounded."""

    def __init__(self, max_principals: int = 256) -> None:
        """Initialize store with capacity limit."""
        if max_principals <= 0:
            raise ValueError("max_principals must be positive")
        self._max_principals = max_principals
        self._store: OrderedDict[str, Tuple[float, float]] = OrderedDict()

    def put(self, principal_id: str, state: Tuple[float, float]) -> None:
        """Upsert state and evict least-recently-used principal when full."""
        if principal_id in self._store:
            self._store.move_to_end(principal_id)
        elif len(self._store) >= self._max_principals:
            self._store.popitem(last=False)
        self._store[principal_id] = state

    def get(self, principal_id: str) -> Optional[Tuple[float, float]]:
        """Retrieve state and mark principal recently used."""
        val = self._store.get(principal_id)
        if val is not None:
            self._store.move_to_end(principal_id)
        return val

    def __len__(self) -> int:
        return len(self._store)
