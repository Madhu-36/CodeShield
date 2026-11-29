from abc import ABC, abstractmethod
from .models import AnomalyHeuristic

class IArgusSentinel(ABC):
    @abstractmethod
    def inspect_process_tree(self, proc_name: str, forks: int) -> AnomalyHeuristic:
        pass
