from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from .models import SbomAuditReport


class IHalcyonSBOM(ABC):
    """Contract for generating and auditing Software Bill of Materials manifests."""

    @abstractmethod
    def audit_dependencies(
        self,
        dependencies: List[str],
        source_label: str = "inline",
        license_overrides: Optional[Dict[str, str]] = None,
    ) -> SbomAuditReport:
        """Audit normalized dependency specifiers against SPDX policy."""
        raise NotImplementedError
