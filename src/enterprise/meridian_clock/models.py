from pydantic import BaseModel, Field


class ClockPolicy(BaseModel):
    """Acceptable past/future clock skew thresholds for hardware authorization tickets."""

    max_past_skew_seconds: float = Field(default=60.0, ge=1.0)
    max_future_skew_seconds: float = Field(default=5.0, ge=0.0)


class FreshnessVerdict(BaseModel):
    """Outcome of validating ticket timestamp bounds and monotonic device sequence."""

    device_id: str
    accepted: bool
    sequence_no: int
    reason: str
