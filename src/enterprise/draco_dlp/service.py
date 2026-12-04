import re
from typing import List, Optional, Pattern, Tuple
from .interfaces import IDracoDLP
from .models import DLPFinding, DLPScanResult

DEFAULT_DLP_RULES: List[Tuple[str, Pattern[str]]] = [
    ("PEM_PRIVATE_KEY", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
    ("AWS_ACCESS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GITHUB_PAT", re.compile(r"\bghp_[A-Za-z0-9_]{20,}\b")),
    ("API_BEARER_KEY", re.compile(r"\bsk-[A-Za-z0-9\-_]{16,}\b")),
    ("AUTH_HEADER", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*")),
]


class DracoDLPService(IDracoDLP):
    """Scans terminal logs and AI payloads to mask credentials before egress."""

    def __init__(self, rules: Optional[List[Tuple[str, Pattern[str]]]] = None) -> None:
        """Initialize service with compiled regex redaction rules."""
        self._rules = rules or DEFAULT_DLP_RULES

    def scan_and_redact(self, text: str) -> DLPScanResult:
        """Replace every detected credential pattern with a non-sensitive category tag."""
        sanitized = text or ""
        findings: List[DLPFinding] = []
        total_matches = 0

        for category, pattern in self._rules:
            sanitized, count = pattern.subn(f"[REDACTED:{category}]", sanitized)
            if count > 0:
                total_matches += count
                findings.append(DLPFinding(category=category, count=count))

        return DLPScanResult(
            redacted_text=sanitized,
            secrets_found=total_matches,
            has_leaks=total_matches > 0,
            findings=findings,
        )
