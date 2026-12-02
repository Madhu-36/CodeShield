from collections import deque
from typing import Deque, Set


class ReplayNonceWindow:
    """Bounded FIFO replay guard tracking recently redeemed hardware signatures."""

    def __init__(self, capacity: int = 1024) -> None:
        """Create a bounded nonce window evicting oldest entries past capacity."""
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._order: Deque[str] = deque()
        self._seen: Set[str] = set()

    def record_once(self, nonce: str) -> bool:
        """Record a nonce if unseen; return False if replayed."""
        if nonce in self._seen:
            return False
        if len(self._order) >= self._capacity:
            oldest = self._order.popleft()
            self._seen.discard(oldest)
        self._order.append(nonce)
        self._seen.add(nonce)
        return True

    def __len__(self) -> int:
        return len(self._seen)
