import hashlib
import json
import re
import tomllib
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from .interfaces import IHalcyonSBOM
from .models import SbomAuditReport, SbomComponent, SbomPolicy

DEFAULT_SPDX_LICENSES: Dict[str, str] = {
    "tree-sitter": "MIT",
    "tree-sitter-python": "MIT",
    "chromadb": "Apache-2.0",
    "pydantic": "MIT",
    "typer": "MIT",
    "openai": "Apache-2.0",
    "pytest": "MIT",
    "fastapi": "MIT",
    "uvicorn": "BSD-3-Clause",
    "httpx": "BSD-3-Clause",
    "rich": "MIT",
    "requests": "Apache-2.0",
}


class HalcyonSBOMService(IHalcyonSBOM):
    """Parses PEP 508 manifests, enforces SPDX license rules, and computes reproducible BOM hashes."""

    SPEC_SPLIT_RE = re.compile(r"(==|>=|<=|~=|!=|<|>|\[|;)")

    def __init__(self, policy: Optional[SbomPolicy] = None) -> None:
        """Initialize SBOM engine with SPDX allow/block policy."""
        self.policy = policy or SbomPolicy()

    @classmethod
    def parse_pep508(cls, raw_spec: str) -> Tuple[str, str]:
        """Extract PEP 503 canonical package name and version constraint."""
        cleaned = (raw_spec or "").split("#", 1)[0].strip()
        if not cleaned:
            return "", ""
        no_marker = cleaned.split(";", 1)[0].strip()
        parts = cls.SPEC_SPLIT_RE.split(no_marker, maxsplit=1)
        name = parts[0].strip().lower().replace("_", "-")
        remainder = "".join(parts[1:]).strip() if len(parts) > 1 else "unpinned"
        # Strip extras prefix if version operator follows, keeping unpinned when only extras present
        if remainder.startswith("[") and "]" in remainder:
            after_extras = remainder.split("]", 1)[1].strip()
            version_spec = after_extras or "unpinned"
        else:
            version_spec = remainder or "unpinned"
        return name, version_spec

    def audit_dependencies(
        self,
        dependencies: List[str],
        source_label: str = "inline",
        license_overrides: Optional[Dict[str, str]] = None,
    ) -> SbomAuditReport:
        """Resolve SPDX licenses cleanly, collect policy violations, and hash canonical inventory."""
        overrides = {k.lower().replace("_", "-"): v for k, v in (license_overrides or {}).items()}
        allowed_set = {lic.upper() for lic in self.policy.allowed_licenses}
        blocked_set = {lic.upper() for lic in self.policy.blocked_licenses}

        parsed: Dict[str, Tuple[str, str]] = {}
        for dep in dependencies:
            name, ver = self.parse_pep508(dep)
            if not name:
                continue
            spdx = overrides.get(name, DEFAULT_SPDX_LICENSES.get(name, "UNKNOWN"))
            parsed[name] = (ver, spdx)

        components: List[SbomComponent] = []
        violations: List[str] = []

        for name in sorted(parsed.keys()):
            ver, spdx = parsed[name]
            spdx_upper = spdx.upper()

            if spdx_upper in blocked_set:
                is_ok = False
                violations.append(f"{name}: blocked SPDX license '{spdx}'")
            elif spdx_upper == "UNKNOWN":
                is_ok = self.policy.allow_unknown_licenses
                if not is_ok:
                    violations.append(f"{name}: unverified UNKNOWN license disallowed under strict policy")
            elif allowed_set and spdx_upper not in allowed_set:
                is_ok = False
                violations.append(f"{name}: license '{spdx}' not in allowed SPDX list")
            else:
                is_ok = True

            components.append(
                SbomComponent(
                    name=name,
                    version_spec=ver,
                    spdx_license=spdx,
                    compliant=is_ok,
                )
            )

        canonical_bom = json.dumps([c.model_dump() for c in components], sort_keys=True)
        bom_sha256 = hashlib.sha256(canonical_bom.encode("utf-8")).hexdigest()

        return SbomAuditReport(
            manifest_source=source_label,
            total_components=len(components),
            compliant=len(violations) == 0,
            bom_sha256=bom_sha256,
            violations=violations,
            components=components,
        )

    def audit_pyproject(
        self,
        pyproject_path: str = "pyproject.toml",
        license_overrides: Optional[Dict[str, str]] = None,
    ) -> SbomAuditReport:
        """Load dependencies cleanly from a pyproject.toml manifest and run SPDX compliance audit."""
        path = Path(pyproject_path)
        if not path.exists():
            return SbomAuditReport(
                manifest_source=str(path),
                total_components=0,
                compliant=False,
                bom_sha256=hashlib.sha256(b"[]").hexdigest(),
                violations=[f"Manifest not found: {path}"],
                components=[],
            )

        data = tomllib.loads(path.read_text(encoding="utf-8"))
        deps = list(data.get("project", {}).get("dependencies", []))
        return self.audit_dependencies(deps, source_label=path.name, license_overrides=license_overrides)
