import re
from typing import Dict, List, Optional, Tuple
from .interfaces import ITalonGuard
from .models import PackageAuditConfig, PackageRiskReport

POPULAR_PACKAGES: Dict[str, List[str]] = {
    "pypi": [
        "requests",
        "pydantic",
        "fastapi",
        "typer",
        "pytest",
        "uvicorn",
        "chromadb",
        "cryptography",
        "numpy",
        "rich",
    ],
    "npm": [
        "react",
        "express",
        "lodash",
        "axios",
        "typescript",
        "next",
        "zod",
        "vite",
    ],
}


def _levenshtein(a: str, b: str) -> int:
    """Compute Levenshtein edit distance between two normalized strings."""
    if len(a) < len(b):
        return _levenshtein(b, a)
    if not b:
        return len(a)

    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j] + 1, prev[j + 1] + 1, prev[j] + cost))
        prev = curr
    return prev[-1]


class TalonGuardService(ITalonGuard):
    """Audits package install targets for typosquatting and policy violations."""

    def __init__(self, config: Optional[PackageAuditConfig] = None) -> None:
        """Initialize the supply-chain guard with audit configuration."""
        self.config = config or PackageAuditConfig()

    def inspect_package(self, package_spec: str, ecosystem: str = "pypi") -> PackageRiskReport:
        """Parse a package specifier and check blocklists, typosquatting, and version pinning."""
        eco = ecosystem.strip().lower()
        name, pinned = self._parse_spec(package_spec, eco)
        warnings: List[str] = []

        if not name:
            return PackageRiskReport(
                package_name="",
                ecosystem=eco,
                pinned=False,
                risk_level="HIGH",
                warnings=["Empty or unparseable package specifier."],
                approved=False,
            )

        if name in {b.lower() for b in self.config.blocked_packages}:
            return PackageRiskReport(
                package_name=name,
                ecosystem=eco,
                pinned=pinned,
                risk_level="CRITICAL",
                warnings=[f"Package '{name}' is explicitly blocklisted."],
                approved=False,
            )

        similar = self._find_typosquat_match(name, eco)
        if similar:
            warnings.append(
                f"Potential typosquatting detected: '{name}' closely resembles trusted package '{similar}'."
            )
            return PackageRiskReport(
                package_name=name,
                ecosystem=eco,
                pinned=pinned,
                risk_level="HIGH",
                similar_to=similar,
                warnings=warnings,
                approved=False,
            )

        if not pinned:
            warnings.append("Version is unpinned; reproducible builds recommend explicit pinning.")
            if self.config.require_pinned_version:
                return PackageRiskReport(
                    package_name=name,
                    ecosystem=eco,
                    pinned=False,
                    risk_level="MEDIUM",
                    warnings=warnings,
                    approved=False,
                )

        return PackageRiskReport(
            package_name=name,
            ecosystem=eco,
            pinned=pinned,
            risk_level="LOW",
            warnings=warnings,
            approved=True,
        )

    def _parse_spec(self, package_spec: str, ecosystem: str) -> Tuple[str, bool]:
        """Extract canonical package name and whether a version pin is present."""
        raw = (package_spec or "").strip()
        if not raw:
            return "", False

        if ecosystem == "npm":
            # Handle scoped packages such as @types/node@20.0.0
            if raw.startswith("@") and "@" in raw[1:]:
                idx = raw.rfind("@")
                return raw[:idx].lower(), True
            if not raw.startswith("@") and "@" in raw:
                name_part, _ = raw.split("@", 1)
                return name_part.lower(), True
            return raw.lower(), False

        # PyPI specifier parsing: strip extras and version operators
        pinned = bool(re.search(r"(==|>=|<=|~=|!=|<|>)", raw))
        base = re.split(r"(\[|==|>=|<=|~=|!=|<|>)", raw, maxsplit=1)[0]
        return base.strip().lower().replace("_", "-"), pinned

    def _find_typosquat_match(self, name: str, ecosystem: str) -> Optional[str]:
        """Return a closely matching trusted package name if edit distance falls in alert range."""
        candidates = POPULAR_PACKAGES.get(ecosystem, [])
        if name in candidates:
            return None

        best_match: Optional[str] = None
        best_dist = self.config.max_edit_distance_alert + 1
        for trusted in candidates:
            # Skip very short names from 2-edit false positives
            max_allowed = 1 if len(trusted) <= 4 else self.config.max_edit_distance_alert
            dist = _levenshtein(name, trusted)
            if 1 <= dist <= max_allowed and dist < best_dist:
                best_dist = dist
                best_match = trusted
        return best_match
