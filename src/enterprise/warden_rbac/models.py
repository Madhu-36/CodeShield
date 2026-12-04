from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class RolePolicy(BaseModel):
    """Defines permitted capabilities and workspace root for an agent role."""

    workspace_root: str = "."
    role_capabilities: Dict[str, List[str]] = Field(
        default_factory=lambda: {
            "reader": ["read"],
            "tester": ["read", "execute_test"],
            "maintainer": ["read", "write", "execute_test"],
        }
    )
    protected_segments: List[str] = Field(
        default_factory=lambda: [".env", ".git/hooks", "id_rsa"]
    )


class CapabilityDecision(BaseModel):
    """Authorization outcome for a role attempting an action on a workspace path."""

    role: str
    capability: str
    resolved_path: Optional[str] = None
    allowed: bool
    reason: str
