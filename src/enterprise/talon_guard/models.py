from typing import List, Optional
from pydantic import BaseModel, Field


class PackageAuditConfig(BaseModel):
    """Policy rules for inspecting AI-proposed package installations."""

    require_pinned_version: bool = False
    max_edit_distance_alert: int = Field(default=2, ge=1, le=3)
    blocked_packages: List[str] = Field(
        default_factory=lambda: ["malicious-demo-pkg", "ctx-compromised"]
    )


class PackageRiskReport(BaseModel):
    """Verification outcome for a proposed dependency specification."""

    package_name: str
    ecosystem: str
    pinned: bool
    risk_level: str
    similar_to: Optional[str] = None
    warnings: List[str] = Field(default_factory=list)
    approved: bool
