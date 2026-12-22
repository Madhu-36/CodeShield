from abc import ABC, abstractmethod
from typing import List
from .models import OverlayPreviewReport, WriteOperation


class IMirageSandbox(ABC):
    """Contract for dry-run filesystem overlay verification prior to mutation."""

    @abstractmethod
    def preview_batch(self, operations: List[WriteOperation]) -> OverlayPreviewReport:
        """Inspect staged writes against protected globs and batch resource quotas."""
        raise NotImplementedError
