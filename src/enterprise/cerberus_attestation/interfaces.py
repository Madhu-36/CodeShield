from abc import ABC, abstractmethod
from .models import HexagonQuote

class ICerberusAttestation(ABC):
    @abstractmethod
    def verify_quote(self, quote: HexagonQuote) -> bool:
        pass
