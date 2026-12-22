import fnmatch
import hashlib
from typing import List, Optional
from .interfaces import IMirageSandbox
from .models import OverlayConfig, OverlayPreviewReport, WriteOperation


class MirageSandboxService(IMirageSandbox):
    """Stages proposed agent file edits virtually to quantify blast radius and policy compliance."""

    def __init__(self, config: Optional[OverlayConfig] = None) -> None:
        """Initialize overlay analyzer with protected glob patterns and size budgets."""
        self.config = config or OverlayConfig()

    def _is_protected(self, rel_path: str) -> bool:
        """Return True if normalized path matches any protected glob rule."""
        norm = rel_path.replace("\\", "/")
        while norm.startswith("./"):
            norm = norm[2:]
        norm = norm.lstrip("/")
        return any(fnmatch.fnmatch(norm, pattern) for pattern in self.config.protected_globs)

    def preview_batch(self, operations: List[WriteOperation]) -> OverlayPreviewReport:
        """Evaluate staged file operations without mutating disk state."""
        if len(operations) > self.config.max_files_per_batch:
            return OverlayPreviewReport(
                approved=False,
                files_added=0,
                files_modified=0,
                bytes_delta=0,
                reason=f"Batch exceeds max_files_per_batch ({len(operations)} > {self.config.max_files_per_batch}).",
            )

        added = 0
        modified = 0
        total_bytes = 0
        blocked: List[str] = []

        for op in operations:
            encoded = op.content.encode("utf-8")
            total_bytes += len(encoded)
            digest = hashlib.sha256(encoded).hexdigest()

            if self._is_protected(op.path):
                blocked.append(op.path)

            if op.previous_sha256 is None:
                added += 1
            elif op.previous_sha256 != digest:
                modified += 1

        if blocked:
            return OverlayPreviewReport(
                approved=False,
                files_added=added,
                files_modified=modified,
                bytes_delta=total_bytes,
                blocked_paths=blocked,
                reason=f"Mutation targets protected configuration pattern(s): {', '.join(blocked)}.",
            )

        if total_bytes > self.config.max_total_bytes:
            return OverlayPreviewReport(
                approved=False,
                files_added=added,
                files_modified=modified,
                bytes_delta=total_bytes,
                reason=f"Batch byte size ({total_bytes}) exceeds max_total_bytes ({self.config.max_total_bytes}).",
            )

        return OverlayPreviewReport(
            approved=True,
            files_added=added,
            files_modified=modified,
            bytes_delta=total_bytes,
            reason="Virtual overlay batch within blast-radius policy.",
        )
