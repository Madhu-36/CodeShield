from typing import List
from pydantic import BaseModel, Field


class EntropyConfig(BaseModel):
    """Thresholds controlling high-entropy candidate detection."""

    min_token_length: int = Field(default=20, ge=8)
    entropy_threshold: float = Field(default=4.3, ge=2.0, le=6.5)


class EntropyTokenFinding(BaseModel):
    """Metadata describing a flagged high-entropy token."""

    length: int
    entropy_bits: float


class EntropyScanReport(BaseModel):
    """Sanitized output and summary of high-entropy findings."""

    redacted_text: str
    high_entropy_count: int
    has_suspicious_tokens: bool
    findings: List[EntropyTokenFinding] = Field(default_factory=list)
