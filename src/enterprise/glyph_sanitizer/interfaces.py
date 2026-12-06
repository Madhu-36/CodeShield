from abc import ABC, abstractmethod
from .models import GlyphScanReport


class IGlyphSanitizer(ABC):
    """Contract for scanning source snippets or agent prompts for hidden Unicode."""

    @abstractmethod
    def scan_text(self, text: str) -> GlyphScanReport:
        """Inspect text for BiDi controls, zero-width chars, and mixed homoglyphs."""
        raise NotImplementedError
