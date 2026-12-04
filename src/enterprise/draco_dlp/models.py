from typing import List
from pydantic import BaseModel, Field


class DLPFinding(BaseModel):
    """Metadata describing a redacted sensitive pattern match."""

    category: str
    count: int = Field(ge=1)


class DLPScanResult(BaseModel):
    """Sanitized text output and summary of redacted credential categories."""

    redacted_text: str
    secrets_found: int
    has_leaks: bool
    findings: List[DLPFinding] = Field(default_factory=list)
