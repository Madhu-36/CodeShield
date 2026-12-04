from pathlib import Path
from typing import Optional
from .interfaces import IWardenRBAC
from .models import CapabilityDecision, RolePolicy


class WardenRBACService(IWardenRBAC):
    """Enforces scoped agent role permissions and workspace boundary confinement."""

    def __init__(self, policy: Optional[RolePolicy] = None) -> None:
        """Initialize service with role definitions and canonical workspace root."""
        self.policy = policy or RolePolicy()
        self._root = Path(self.policy.workspace_root).resolve()

    def authorize(self, role: str, capability: str, target_path: str) -> CapabilityDecision:
        """Verify role membership, capability grant, and confinement inside workspace root."""
        role_key = (role or "").strip().lower()
        cap_key = (capability or "").strip().lower()

        allowed_caps = self.policy.role_capabilities.get(role_key)
        if allowed_caps is None:
            return CapabilityDecision(
                role=role_key,
                capability=cap_key,
                allowed=False,
                reason=f"Unknown or unprivileged role '{role_key}'.",
            )

        if cap_key not in allowed_caps:
            return CapabilityDecision(
                role=role_key,
                capability=cap_key,
                allowed=False,
                reason=f"Role '{role_key}' lacks capability '{cap_key}'.",
            )

        raw_target = (target_path or "").strip()
        if not raw_target:
            return CapabilityDecision(
                role=role_key,
                capability=cap_key,
                allowed=False,
                reason="Empty target path cannot be authorized.",
            )

        candidate = Path(raw_target)
        resolved = (candidate if candidate.is_absolute() else (self._root / candidate)).resolve()

        if not resolved.is_relative_to(self._root):
            return CapabilityDecision(
                role=role_key,
                capability=cap_key,
                resolved_path=str(resolved),
                allowed=False,
                reason="Path traversal outside configured workspace root is denied.",
            )

        rel_posix = resolved.relative_to(self._root).as_posix().lower()
        for protected in self.policy.protected_segments:
            seg = protected.lower().strip("/")
            if f"/{seg}/" in f"/{rel_posix}/":
                if cap_key != "read":
                    return CapabilityDecision(
                        role=role_key,
                        capability=cap_key,
                        resolved_path=str(resolved),
                        allowed=False,
                        reason=f"Mutative access to protected target '{protected}' is blocked.",
                    )

        return CapabilityDecision(
            role=role_key,
            capability=cap_key,
            resolved_path=str(resolved),
            allowed=True,
            reason="Authorized within workspace boundary.",
        )
