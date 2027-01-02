from typing import List
from pydantic import BaseModel, Field


class SbomPolicy(BaseModel):
    """SPDX license policy governing repository dependency manifests."""

    allowed_licenses: List[str] = Field(
        default_factory=lambda: [
            "MIT",
            "Apache-2.0",
            "BSD-3-Clause",
            "BSD-2-Clause",
            "ISC",
            "PSF-2.0",
        ]
    )
    blocked_licenses: List[str] = Field(
        default_factory=lambda: ["AGPL-3.0-only", "GPL-3.0-only", "SSPL-1.0"]
    )
    allow_unknown_licenses: bool = True


class SbomComponent(BaseModel):
    """Normalized package entry with resolved specifier and SPDX license tag."""

    name: str
    version_spec: str
    spdx_license: str
    compliant: bool


class SbomAuditReport(BaseModel):
    """Reproducible SBOM inventory with deterministic SHA-256 fingerprint."""

    manifest_source: str
    total_components: int = Field(ge=0)
    compliant: bool
    bom_sha256: str
    violations: List[str] = Field(default_factory=list)
    components: List[SbomComponent] = Field(default_factory=list)
