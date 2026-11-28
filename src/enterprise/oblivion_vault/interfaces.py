from abc import ABC, abstractmethod
from typing import Dict, Any

class IOblivionVault(ABC):
    @abstractmethod
    def store_ephemeral_secret(self, key: str, value: str) -> str:
        pass
    @abstractmethod
    def wipe_memory(self, token_id: str) -> bool:
        pass
