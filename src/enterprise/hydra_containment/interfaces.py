from abc import ABC, abstractmethod
from typing import Dict, Any

class IHydraContainment(ABC):
    @abstractmethod
    def isolate_process(self, pid: int) -> Dict[str, Any]:
        pass
