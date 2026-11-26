from pydantic import BaseModel, Field
from typing import List

class SpectreThreatReport(BaseModel):
    file_path: str
    threat_score: float = Field(ge=0.0, le=100.0)
    detected_vectors: List[str] = Field(default_factory=list)
    safe_for_ingestion: bool = True
