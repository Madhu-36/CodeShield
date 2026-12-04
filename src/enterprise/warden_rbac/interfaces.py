from abc import ABC, abstractmethod
from .models import CapabilityDecision


class IWardenRBAC(ABC):
    """Contract for enforcing role capabilities and path confinement."""

    @abstractmethod
    def authorize(self, role: str, capability: str, target_path: str) -> CapabilityDecision:
        """Evaluate whether a role may perform capability on target_path."""
        raise NotImplementedError
