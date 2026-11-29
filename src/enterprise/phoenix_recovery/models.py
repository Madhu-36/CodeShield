from pydantic import BaseModel, Field
from typing import List, Optional

class SnapshotMeta(BaseModel):
    snapshot_id: str
    tracked_files_count: int = Field(default=0, ge=0)
    committed: bool = True
    rollback_available: bool = True
