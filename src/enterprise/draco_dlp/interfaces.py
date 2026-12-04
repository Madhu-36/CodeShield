from abc import ABC, abstractmethod
from .models import DLPScanResult


class IDracoDLP(ABC):
    """Abstract contract for inspecting and redacting outbound text payloads."""

    @abstractmethod
    def scan_and_redact(self, text: str) -> DLPScanResult:
        """Detect sensitive secrets or keys and mask them cleanly."""
        raise NotImplementedError
