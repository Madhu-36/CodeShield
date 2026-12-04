from collections import deque
from typing import Deque, Set


class DigestMemoizer:
    """Bounded set cache tracking already-verified artifact SHA-256 digests."""

    def __init__(self, max_entries: int = 512) -> None:
        """Initialize digest cache with FIFO eviction above max_entries."""
        if max_entries <= 0:
            raise ValueError("max_entries must be positive")
        self._max_entries = max_entries
        self._queue: Deque[str] = deque()
        self._digests: Set[str] = set()

    def mark_verified(self, sha256_digest: str) -> None:
        """Record a verified digest cleanly within capacity bounds."""
        if sha256_digest in self._digests:
            return
        if len(self._queue) >= self._max_entries:
            evicted = self._queue.popleft()
            self._digests.discard(evicted)
        self._queue.append(sha256_digest)
        self._digests.add(sha256_digest)

    def is_verified(self, sha256_digest: str) -> bool:
        """Return True if sha256_digest is still present in the verified cache."""
        return sha256_digest in self._digests
