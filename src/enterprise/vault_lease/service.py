import hashlib
import time
from typing import Dict, Optional
from .interfaces import IVaultLease
from .models import LeaseCheckResult, LeasePolicy, PrivilegeLease


class VaultLeaseService(IVaultLease):
    """Issues time-boxed ephemeral privilege leases with strict TTL and revocation."""

    def __init__(self, policy: Optional[LeasePolicy] = None) -> None:
        """Configure maximum TTL, active lease cap, and in-memory lease store."""
        self.policy = policy or LeasePolicy()
        self._leases: Dict[str, PrivilegeLease] = {}
        self._counter = 0

    def active_count(self, now: Optional[float] = None) -> int:
        """Count non-revoked, non-expired leases at the given timestamp."""
        ts = time.time() if now is None else now
        return sum(
            1
            for lease in self._leases.values()
            if not lease.revoked and ts < lease.expires_at
        )

    def issue_lease(
        self, principal: str, scope: str, ttl_seconds: int = 60, now: Optional[float] = None
    ) -> PrivilegeLease:
        """Issue a bounded JIT lease or raise ValueError if active cap is exceeded."""
        ts = time.time() if now is None else now
        if self.active_count(now=ts) >= self.policy.max_active_leases:
            raise ValueError("Maximum active JIT privilege lease capacity reached.")
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive.")

        capped_ttl = min(ttl_seconds, self.policy.max_ttl_seconds)
        self._counter += 1
        seed = f"{principal}:{scope}:{ts}:{self._counter}".encode("utf-8")
        lease_id = f"LEASE-{hashlib.sha256(seed).hexdigest()[:12]}"

        lease = PrivilegeLease(
            lease_id=lease_id,
            principal=principal,
            scope=scope,
            issued_at=ts,
            expires_at=ts + capped_ttl,
            revoked=False,
        )
        self._leases[lease_id] = lease
        return lease

    def revoke_lease(self, lease_id: str) -> bool:
        """Explicitly revoke a lease before its TTL expires."""
        lease = self._leases.get(lease_id)
        if lease is None or lease.revoked:
            return False
        self._leases[lease_id] = lease.model_copy(update={"revoked": True})
        return True

    def verify_lease(
        self, lease_id: str, required_scope: str, now: Optional[float] = None
    ) -> LeaseCheckResult:
        """Check whether lease exists, matches required_scope, and has not expired or revoked."""
        lease = self._leases.get(lease_id)
        if lease is None:
            return LeaseCheckResult(lease_id=lease_id, valid=False, reason="Lease not found.")
        if lease.revoked:
            return LeaseCheckResult(lease_id=lease_id, valid=False, reason="Lease has been revoked.")

        ts = time.time() if now is None else now
        if ts >= lease.expires_at:
            return LeaseCheckResult(lease_id=lease_id, valid=False, reason="Lease TTL has expired.")
        if lease.scope != required_scope:
            return LeaseCheckResult(
                lease_id=lease_id,
                valid=False,
                reason=f"Scope mismatch: expected '{required_scope}', held '{lease.scope}'.",
            )

        return LeaseCheckResult(
            lease_id=lease_id,
            valid=True,
            reason="JIT privilege lease verified active.",
            remaining_seconds=round(lease.expires_at - ts, 3),
        )
