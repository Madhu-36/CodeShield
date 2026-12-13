from typing import Dict, List
from pydantic import BaseModel, Field


class EnvGuardPolicy(BaseModel):
    """Policy rules specifying high-risk linker and shell injection env variables."""

    hijack_variables: List[str] = Field(
        default_factory=lambda: [
            "LD_PRELOAD",
            "LD_LIBRARY_PATH",
            "DYLD_INSERT_LIBRARIES",
            "DYLD_LIBRARY_PATH",
            "BASH_ENV",
            "PYTHONINSPECT",
            "NODE_OPTIONS",
        ]
    )
    protected_keys: List[str] = Field(
        default_factory=lambda: ["PATH", "HOME", "CODESHIELD_MODE"]
    )


class EnvBaseline(BaseModel):
    """Stores keyed SHA-256 hashes of protected environment variables without plaintext values."""

    key_digests: Dict[str, str] = Field(default_factory=dict)


class EnvAuditReport(BaseModel):
    """Result of inspecting an environment mapping or inline command assignments."""

    safe: bool
    hijack_detected: List[str] = Field(default_factory=list)
    drifted_keys: List[str] = Field(default_factory=list)
    reason: str
