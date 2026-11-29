from typing import Dict
from .interfaces import IPhoenixRecovery
from .models import SnapshotMeta

class PhoenixRecoveryService(IPhoenixRecovery):
    def __init__(self):
        self._snapshots: Dict[str, SnapshotMeta] = {}

    def create_snapshot(self, snapshot_id: str, file_count: int) -> SnapshotMeta:
        meta = SnapshotMeta(snapshot_id=snapshot_id, tracked_files_count=file_count)
        self._snapshots[snapshot_id] = meta
        return meta

    def rollback(self, snapshot_id: str) -> bool:
        if snapshot_id in self._snapshots:
            self._snapshots[snapshot_id].rollback_available = False
            return True
        return False
