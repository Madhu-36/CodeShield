import time
from typing import Dict, Literal, Optional
from .interfaces import IObsidianLock
from .models import ExecutionLockLease, LockAcquisitionResult, LockPolicy


class ObsidianLockService(IObsidianLock):
    """Manages shared/exclusive resource locks with TTL expiry and monotonic fencing tokens."""

    def __init__(self, policy: Optional[LockPolicy] = None) -> None:
        """Initialize lock table and monotonic fencing counter."""
        self.policy = policy or LockPolicy()
        self._locks: Dict[str, ExecutionLockLease] = {}
        self._fencing_counter = 0

    def _next_token(self) -> int:
        self._fencing_counter += 1
        return self._fencing_counter

    def _evict_if_expired(self, resource: str, ts: float) -> None:
        lease = self._locks.get(resource)
        if lease is not None and ts >= lease.expires_at:
            del self._locks[resource]

    def active_lock_count(self, now: Optional[float] = None) -> int:
        """Prune expired locks and return the number of active locked resources."""
        ts = time.time() if now is None else now
        for res in list(self._locks.keys()):
            self._evict_if_expired(res, ts)
        return len(self._locks)

    def acquire(
        self,
        resource: str,
        owner: str,
        mode: Literal["shared", "exclusive"] = "exclusive",
        ttl_seconds: Optional[float] = None,
        now: Optional[float] = None,
    ) -> LockAcquisitionResult:
        """Acquire a shared or exclusive lease on resource with strict fencing tokens."""
        res_key = (resource or "").strip()
        owner_key = (owner or "").strip()
        if not res_key or not owner_key:
            return LockAcquisitionResult(
                resource=res_key,
                acquired=False,
                mode=mode,
                owner=owner_key,
                reason="Both resource and owner identifiers are required.",
            )

        ts = time.time() if now is None else now
        self._evict_if_expired(res_key, ts)

        raw_ttl = self.policy.default_ttl_seconds if ttl_seconds is None else ttl_seconds
        if raw_ttl <= 0:
            raise ValueError("ttl_seconds must be positive")
        ttl = min(raw_ttl, self.policy.max_ttl_seconds)

        existing = self._locks.get(res_key)
        if existing is None:
            token = self._next_token()
            self._locks[res_key] = ExecutionLockLease(
                resource=res_key,
                mode=mode,
                owners={owner_key},
                fencing_token=token,
                acquired_at=ts,
                expires_at=ts + ttl,
            )
            return LockAcquisitionResult(
                resource=res_key,
                acquired=True,
                mode=mode,
                owner=owner_key,
                fencing_token=token,
                reason=f"Acquired {mode} lock with fencing token #{token}.",
            )

        # Shared read locks may stack cleanly when existing mode is shared
        if existing.mode == "shared" and mode == "shared":
            existing.owners.add(owner_key)
            existing.expires_at = max(existing.expires_at, ts + ttl)
            return LockAcquisitionResult(
                resource=res_key,
                acquired=True,
                mode="shared",
                owner=owner_key,
                fencing_token=existing.fencing_token,
                reason=f"Joined shared lock with fencing token #{existing.fencing_token}.",
            )

        # Re-entrant refresh for sole exclusive owner
        if existing.mode == "exclusive" and mode == "exclusive" and existing.owners == {owner_key}:
            token = self._next_token()
            existing.fencing_token = token
            existing.expires_at = ts + ttl
            return LockAcquisitionResult(
                resource=res_key,
                acquired=True,
                mode="exclusive",
                owner=owner_key,
                fencing_token=token,
                reason=f"Refreshed exclusive lock with fencing token #{token}.",
            )

        holders = ", ".join(sorted(existing.owners))
        return LockAcquisitionResult(
            resource=res_key,
            acquired=False,
            mode=mode,
            owner=owner_key,
            reason=f"Resource '{res_key}' is currently locked ({existing.mode}) by [{holders}].",
        )

    def release(
        self,
        resource: str,
        owner: str,
        fencing_token: Optional[int] = None,
    ) -> bool:
        """Release resource lock for owner, verifying fencing_token if supplied."""
        existing = self._locks.get((resource or "").strip())
        if existing is None or owner not in existing.owners:
            return False
        if fencing_token is not None and fencing_token != existing.fencing_token:
            return False

        existing.owners.discard(owner)
        if not existing.owners:
            del self._locks[existing.resource]
        return True

    def is_locked(self, resource: str, now: Optional[float] = None) -> bool:
        """Return True if resource currently holds an active unexpired lock."""
        ts = time.time() if now is None else now
        res_key = (resource or "").strip()
        self._evict_if_expired(res_key, ts)
        return res_key in self._locks
