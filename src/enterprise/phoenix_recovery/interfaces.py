from abc import ABC, abstractmethod
from typing import Dict, Any
from .models import SnapshotMeta

class IPhoenixRecovery(ABC):
    @abstractmethod
    def create_snapshot(self, snapshot_id: str, file_count: int) -> SnapshotMeta:
        pass
    @abstractmethod
    def rollback(self, snapshot_id: str) -> bool:
        pass
