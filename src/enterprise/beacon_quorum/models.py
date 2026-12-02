from typing import List, Optional
from pydantic import BaseModel, Field


class QuorumPolicy(BaseModel):
    """Consensus policy governing Tier 3 privileged action releases."""

    required_approvals: int = Field(default=2, ge=1, le=5)
    ttl_seconds: int = Field(default=120, ge=10)
    trusted_signers: List[str] = Field(
        default_factory=lambda: ["iqoo-npu-key", "workstation-hw-key", "lead-approver-key"]
    )


class SignerApproval(BaseModel):
    """Cryptographic approval submission from a hardware security key."""

    request_id: str
    signer_id: str
    action_digest: str
    signature: str
    issued_at: Optional[float] = None


class QuorumDecision(BaseModel):
    """Aggregated M-of-N quorum state for a pending privileged request."""

    request_id: str
    approvals_collected: int
    required_approvals: int
    quorum_reached: bool
    status: str
