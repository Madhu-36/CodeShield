from abc import ABC, abstractmethod
from .models import EntropyScanReport


class IEntropyWarden(ABC):
    """Contract for heuristic detection of unlabelled high-entropy secrets."""

    @abstractmethod
    def scan_and_redact(self, text: str) -> EntropyScanReport:
        """Identify and mask high-entropy secret tokens without exposing plaintext."""
        raise NotImplementedError
