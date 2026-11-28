import hashlib
from typing import Dict
from .interfaces import IOblivionVault
from .models import OblivionVaultConfig

class OblivionVaultService(IOblivionVault):
    def __init__(self, config: OblivionVaultConfig = None):
        self.config = config or OblivionVaultConfig()
        self._secrets: Dict[str, str] = {}

    def store_ephemeral_secret(self, key: str, value: str) -> str:
        token = hashlib.sha256(f'{key}:{value}'.encode()).hexdigest()[:16]
        self._secrets[token] = value
        return token

    def wipe_memory(self, token_id: str) -> bool:
        if token_id in self._secrets:
            del self._secrets[token_id]
            return True
        return False
