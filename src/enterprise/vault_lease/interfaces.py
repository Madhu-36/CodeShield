from abc import ABC, abstractmethod
from typing import Optional
from .models import LeaseCheckResult, PrivilegeLease


class IVaultLease(ABC):
    """Abstract interface for issuing, verifying, and revoking JIT leases."""

    @abstractmethod
    def issue_lease(
        self, principal: str, scope: str, ttl_seconds: int = 60, now: Optional[float] = None
    ) -> PrivilegeLease:
        """Grant a time-limited privilege lease within policy limits."""
        raise NotImplementedError

    @abstractmethod
    def verify_lease(
        self, lease_id: str, required_scope: str, now: Optional[float] = None
    ) -> LeaseCheckResult:
        """Verify active lease state, scope match, and non-expiration."""
        raise NotImplementedError
