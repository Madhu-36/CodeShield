from abc import ABC, abstractmethod
from typing import Optional
from .models import QuotaDecision


class IQuotaGovernor(ABC):
    """Contract for per-agent execution rate limiting."""

    @abstractmethod
    def consume(
        self, principal_id: str, cost: float = 1.0, now: Optional[float] = None
    ) -> QuotaDecision:
        """Attempt to consume cost tokens for principal_id cleanly."""
        raise NotImplementedError
