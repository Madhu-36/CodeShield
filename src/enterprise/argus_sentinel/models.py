from pydantic import BaseModel, Field
from typing import List, Optional

class AnomalyHeuristic(BaseModel):
    process_name: str
    fork_rate_per_sec: int = Field(default=1, ge=0)
    suspicion_score: float = Field(default=0.0, ge=0.0, le=100.0)
    quarantined: bool = False
