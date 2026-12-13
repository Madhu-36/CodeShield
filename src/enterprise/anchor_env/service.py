import hashlib
import re
from typing import List, Mapping, Optional
from .interfaces import IAnchorEnv
from .models import EnvAuditReport, EnvBaseline, EnvGuardPolicy

INLINE_ENV_ASSIGN_RE = re.compile(
    r"(?:^|[\s;&|])([A-Za-z_][A-Za-z0-9_]*)=(?:'[^']*'|\"[^\"]*\"|[^\s;&|]+)"
)


class AnchorEnvService(IAnchorEnv):
    """Detects dynamic linker env hijacks and unauthorized runtime baseline modifications."""

    def __init__(self, policy: Optional[EnvGuardPolicy] = None) -> None:
        """Initialize with configurable hijack and protected key lists."""
        self.policy = policy or EnvGuardPolicy()
        self._hijack_set = {k.upper() for k in self.policy.hijack_variables}

    @staticmethod
    def _hash_value(key: str, value: str) -> str:
        """Compute deterministic SHA-256 digest without retaining plaintext secret."""
        return hashlib.sha256(f"{key}={value}".encode("utf-8")).hexdigest()

    def capture_baseline(self, env: Mapping[str, str]) -> EnvBaseline:
        """Record SHA-256 digests for protected environment variables."""
        digests = {
            k: self._hash_value(k, env[k])
            for k in self.policy.protected_keys
            if k in env
        }
        return EnvBaseline(key_digests=digests)

    def audit_env(
        self, env: Mapping[str, str], baseline: Optional[EnvBaseline] = None
    ) -> EnvAuditReport:
        """Inspect live env mapping for hijack variables and protected key drift."""
        hijacks: List[str] = [k for k in env.keys() if k.upper() in self._hijack_set]
        drifted: List[str] = []

        if baseline is not None:
            for key, expected_digest in baseline.key_digests.items():
                if key not in env or self._hash_value(key, env[key]) != expected_digest:
                    drifted.append(key)

        safe = not hijacks and not drifted
        reasons: List[str] = []
        if hijacks:
            reasons.append(f"High-risk injection variable(s): {', '.join(sorted(hijacks))}")
        if drifted:
            reasons.append(f"Protected env key drift: {', '.join(sorted(drifted))}")

        return EnvAuditReport(
            safe=safe,
            hijack_detected=sorted(hijacks),
            drifted_keys=sorted(drifted),
            reason="; ".join(reasons) if reasons else "Environment baseline verified clean.",
        )

    def scan_command_env(self, command: str) -> EnvAuditReport:
        """Inspect inline shell environment assignments (e.g. LD_PRELOAD=/tmp/x.so cmd)."""
        found_vars = {m.group(1) for m in INLINE_ENV_ASSIGN_RE.finditer(command or "")}
        hijacks = sorted(v for v in found_vars if v.upper() in self._hijack_set)
        return EnvAuditReport(
            safe=len(hijacks) == 0,
            hijack_detected=hijacks,
            reason=(
                f"Dangerous inline environment hijack attempt: {', '.join(hijacks)}"
                if hijacks
                else "No dangerous inline environment overrides detected."
            ),
        )
