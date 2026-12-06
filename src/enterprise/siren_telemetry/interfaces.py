from abc import ABC, abstractmethod
from typing import Optional
from .models import PostureState, SecuritySignal


class ISirenTelemetry(ABC):
    """Contract for sliding-window security signal ingestion and posture escalation."""

    @abstractmethod
    def ingest(self, signal: SecuritySignal) -> PostureState:
        """Record a security signal and recompute posture state."""
        raise NotImplementedError

    @abstractmethod
    def evaluate_posture(self, now: Optional[float] = None) -> PostureState:
        """Prune expired signals and return current security posture."""
        raise NotImplementedError
