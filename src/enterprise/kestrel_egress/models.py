from typing import List, Optional
from pydantic import BaseModel, Field


class EgressPolicyConfig(BaseModel):
    """Configuration rules for outbound network inspection."""

    allowed_schemes: List[str] = Field(default_factory=lambda: ["https", "http"])
    allowed_domains: Optional[List[str]] = None
    blocked_domains: List[str] = Field(
        default_factory=lambda: ["metadata.google.internal", "localhost"]
    )
    block_private_ips: bool = True


class EgressVerdict(BaseModel):
    """Result of evaluating a proposed outbound target URL."""

    target: str
    hostname: Optional[str] = None
    allowed: bool
    risk_reason: str
