from abc import ABC, abstractmethod
from typing import Optional
from .models import FreshnessVerdict


class IMeridianClock(ABC):
    """Contract for validating hardware ticket freshness and monotonic progression."""

    @abstractmethod
    def validate_ticket(
        self,
        device_id: str,
        issued_at: float,
        sequence_no: int,
        now: Optional[float] = None,
    ) -> FreshnessVerdict:
        """Verify ticket clock bounds and ensure sequence_no advances strictly monotonically."""
        raise NotImplementedError
