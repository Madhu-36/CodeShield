from abc import ABC, abstractmethod
from typing import Literal, Optional
from .models import LockAcquisitionResult


class IObsidianLock(ABC):
    """Contract for acquiring and releasing fenced execution locks."""

    @abstractmethod
    def acquire(
        self,
        resource: str,
        owner: str,
        mode: Literal["shared", "exclusive"] = "exclusive",
        ttl_seconds: Optional[float] = None,
        now: Optional[float] = None,
    ) -> LockAcquisitionResult:
        """Attempt to acquire a shared or exclusive lock on resource."""
        raise NotImplementedError

    @abstractmethod
    def release(
        self,
        resource: str,
        owner: str,
        fencing_token: Optional[int] = None,
    ) -> bool:
        """Release a held lock if owner (and optional fencing_token) matches."""
        raise NotImplementedError

    @abstractmethod
    def is_locked(self, resource: str, now: Optional[float] = None) -> bool:
        """Return True if resource has an active unexpired lock."""
        raise NotImplementedError
