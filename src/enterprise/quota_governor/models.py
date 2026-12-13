from pydantic import BaseModel, Field


class QuotaPolicy(BaseModel):
    """Rate-limit parameters for agent action token buckets."""

    capacity: int = Field(default=60, ge=1)
    refill_per_second: float = Field(default=1.0, ge=0.0)


class QuotaDecision(BaseModel):
    """Result of consuming an execution quota token for a principal."""

    principal_id: str
    allowed: bool
    tokens_remaining: float
    retry_after_seconds: float
    reason: str
