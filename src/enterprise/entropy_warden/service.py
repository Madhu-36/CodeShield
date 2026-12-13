import math
import re
from collections import Counter
from typing import List, Optional
from .interfaces import IEntropyWarden
from .models import EntropyConfig, EntropyScanReport, EntropyTokenFinding

TOKEN_CANDIDATE_RE = re.compile(r"(?<![A-Za-z0-9+/=_-])[A-Za-z0-9+/=_-]{20,}(?![A-Za-z0-9+/=_-])")
URL_OR_PATH_RE = re.compile(r"https?://\S+|[A-Za-z]:\\[^\s]+")


class EntropyWardenService(IEntropyWarden):
    """Detects high-entropy secrets or encoded payloads that evade static prefix rules."""

    def __init__(self, config: Optional[EntropyConfig] = None) -> None:
        """Initialize service with minimum length and Shannon entropy thresholds."""
        self.config = config or EntropyConfig()

    @staticmethod
    def shannon_entropy(token: str) -> float:
        """Compute per-character Shannon entropy in bits for token."""
        if not token:
            return 0.0
        counts = Counter(token)
        length = len(token)
        return -sum((count / length) * math.log2(count / length) for count in counts.values())

    def scan_and_redact(self, text: str) -> EntropyScanReport:
        """Replace non-URL/non-redacted high-entropy candidate tokens cleanly."""
        raw = text or ""
        findings: List[EntropyTokenFinding] = []
        url_spans = [m.span() for m in URL_OR_PATH_RE.finditer(raw)]

        def _in_ignored_span(start: int, end: int) -> bool:
            return any(u_start <= start and end <= u_end for u_start, u_end in url_spans)

        def _replace(match: re.Match[str]) -> str:
            token = match.group(0)
            start, end = match.span()
            if len(token) < self.config.min_token_length or _in_ignored_span(start, end):
                return token
            # Skip already redacted placeholder tags
            prefix_ctx = raw[max(0, start - 10) : start]
            if "[REDACTED:" in prefix_ctx:
                return token
            score = self.shannon_entropy(token)
            if score >= self.config.entropy_threshold:
                findings.append(EntropyTokenFinding(length=len(token), entropy_bits=round(score, 3)))
                return "[REDACTED:HIGH_ENTROPY]"
            return token

        sanitized = TOKEN_CANDIDATE_RE.sub(_replace, raw)
        return EntropyScanReport(
            redacted_text=sanitized,
            high_entropy_count=len(findings),
            has_suspicious_tokens=len(findings) > 0,
            findings=findings,
        )
