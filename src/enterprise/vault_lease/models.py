from typing import Optional
from pydantic import BaseModel, Field


class LeasePolicy(BaseModel):
    """Constraints governing temporary privilege lease issuance."""

    max_ttl_seconds: int = Field(default=300, ge=5)
    max_active_leases: int = Field(default=5, ge=1)


class PrivilegeLease(BaseModel):
    """Time-limited authorization lease bound to an agent and execution scope."""

    lease_id: str
    principal: str
    scope: str
    issued_at: float
    expires_at: float
    revoked: bool = False


class LeaseCheckResult(BaseModel):
    """Outcome of verifying whether a JIT privilege lease is currently valid."""

    lease_id: str
    valid: bool
    reason: str
    remaining_seconds: Optional[float] = None
