from abc import ABC, abstractmethod
from .models import PackageRiskReport


class ITalonGuard(ABC):
    """Abstract contract for supply-chain package verification."""

    @abstractmethod
    def inspect_package(self, package_spec: str, ecosystem: str = "pypi") -> PackageRiskReport:
        """Audit a dependency specification for typosquatting, blocklists, and pinning."""
        raise NotImplementedError
