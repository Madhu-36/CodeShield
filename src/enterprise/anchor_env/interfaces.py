from abc import ABC, abstractmethod
from typing import Mapping, Optional
from .models import EnvAuditReport, EnvBaseline


class IAnchorEnv(ABC):
    """Abstract interface for runtime environment drift and hijack auditing."""

    @abstractmethod
    def capture_baseline(self, env: Mapping[str, str]) -> EnvBaseline:
        """Create a cryptographic digest baseline for protected environment variables."""
        raise NotImplementedError

    @abstractmethod
    def audit_env(
        self, env: Mapping[str, str], baseline: Optional[EnvBaseline] = None
    ) -> EnvAuditReport:
        """Detect dangerous dynamic linker/shell env injections and baseline drift."""
        raise NotImplementedError
