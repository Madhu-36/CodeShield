from collections import OrderedDict
from typing import Optional
from .models import SbomAuditReport


class ManifestFingerprintCache:
    """Bounded FIFO/LRU cache keying SBOM audit reports by manifest file SHA-256."""

    def __init__(self, max_manifests: int = 64) -> None:
        """Initialize bounded manifest report cache."""
        if max_manifests <= 0:
            raise ValueError("max_manifests must be positive")
        self._max_manifests = max_manifests
        self._entries: OrderedDict[str, SbomAuditReport] = OrderedDict()

    def get(self, file_sha256: str) -> Optional[SbomAuditReport]:
        """Return cached report and refresh recency if present."""
        report = self._entries.get(file_sha256)
        if report is not None:
            self._entries.move_to_end(file_sha256)
        return report

    def put(self, file_sha256: str, report: SbomAuditReport) -> None:
        """Store report for manifest digest within capacity."""
        if file_sha256 in self._entries:
            self._entries.move_to_end(file_sha256)
        elif len(self._entries) >= self._max_manifests:
            self._entries.popitem(last=False)
        self._entries[file_sha256] = report

    def __len__(self) -> int:
        return len(self._entries)
