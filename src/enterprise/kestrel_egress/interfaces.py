from abc import ABC, abstractmethod
from .models import EgressVerdict


class IKestrelEgress(ABC):
    """Contract for evaluating outbound network requests prior to execution."""

    @abstractmethod
    def evaluate_target(self, target_url: str) -> EgressVerdict:
        """Inspect a URL or host target and return a deterministic policy verdict."""
        raise NotImplementedError
