from typing import Literal, Optional, Set
from pydantic import BaseModel, Field


class LockPolicy(BaseModel):
    """Lease constraints governing workspace resource mutexes."""

    default_ttl_seconds: float = Field(default=60.0, gt=0.0)
    max_ttl_seconds: float = Field(default=600.0, gt=0.0)


class ExecutionLockLease(BaseModel):
    """Active lock record holding owner(s), mode, fencing token, and expiry."""

    resource: str
    mode: Literal["shared", "exclusive"]
    owners: Set[str] = Field(default_factory=set)
    fencing_token: int = Field(ge=1)
    acquired_at: float
    expires_at: float


class LockAcquisitionResult(BaseModel):
    """Outcome of attempting to acquire or inspect a workspace lock."""

    resource: str
    acquired: bool
    mode: Literal["shared", "exclusive"]
    owner: str
    fencing_token: Optional[int] = None
    reason: str
