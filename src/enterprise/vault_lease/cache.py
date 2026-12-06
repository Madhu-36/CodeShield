from typing import Dict


class ActiveLeaseIndex:
    """In-memory expiration index for fast eviction of stale privilege leases."""

    def __init__(self) -> None:
        """Create an empty lease expiration mapping."""
        self._expirations: Dict[str, float] = {}

    def track(self, lease_id: str, expires_at: float) -> None:
        """Track lease_id expiration timestamp."""
        self._expirations[lease_id] = expires_at

    def sweep_expired(self, now: float) -> int:
        """Evict all lease_ids whose expiration <= now and return evicted count."""
        expired = [lid for lid, exp in self._expirations.items() if now >= exp]
        for lid in expired:
            del self._expirations[lid]
        return len(expired)

    def __len__(self) -> int:
        return len(self._expirations)
