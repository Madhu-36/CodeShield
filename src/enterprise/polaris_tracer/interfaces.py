from abc import ABC, abstractmethod
from .models import PolarisTraceEvent

class IPolarisTracer(ABC):
    @abstractmethod
    def record_syscall(self, pid: int, syscall: str, target: str = None) -> PolarisTraceEvent:
        pass
