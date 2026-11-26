from abc import ABC, abstractmethod
from .models import SpectreThreatReport

class ISpectreScanner(ABC):
    @abstractmethod
    def scan_source(self, source_code: str) -> SpectreThreatReport:
        pass
