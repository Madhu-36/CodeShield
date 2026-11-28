from abc import ABC, abstractmethod
from typing import Dict, Any

class IVortexSandbox(ABC):
    @abstractmethod
    def execute_wasm(self, bytecode_hash: str, gas_limit: int) -> Dict[str, Any]:
        pass
