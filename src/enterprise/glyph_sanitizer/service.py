import re
from typing import Dict, List, Optional, Set
from .interfaces import IGlyphSanitizer
from .models import GlyphFinding, GlyphPolicy, GlyphScanReport

BIDI_CONTROLS: Set[str] = {
    "\u202a", "\u202b", "\u202c", "\u202d", "\u202e",
    "\u2066", "\u2067", "\u2068", "\u2069",
    "\u200e", "\u200f",
}

ZERO_WIDTH_CHARS: Set[str] = {
    "\u200b", "\u200c", "\u200d", "\ufeff", "\u2060",
}

CYRILLIC_CONFUSABLES: Dict[str, str] = {
    "\u0430": "a",
    "\u0435": "e",
    "\u043e": "o",
    "\u0440": "p",
    "\u0441": "c",
    "\u0445": "x",
    "\u0456": "i",
}

TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_\u0400-\u04ff]+")


class GlyphSanitizerService(IGlyphSanitizer):
    """Detects Trojan Source BiDi overrides, zero-width injection, and homoglyph identifiers."""

    def __init__(self, policy: Optional[GlyphPolicy] = None) -> None:
        """Initialize Unicode scanner with configurable detection policy."""
        self.policy = policy or GlyphPolicy()

    def scan_text(self, text: str) -> GlyphScanReport:
        """Inspect text, collect spoofing findings, and return stripped clean text."""
        raw = text or ""
        findings: List[GlyphFinding] = []
        cleaned_chars: List[str] = []

        for ch in raw:
            if ch in BIDI_CONTROLS:
                if self.policy.block_bidi_controls:
                    findings.append(
                        GlyphFinding(
                            category="BIDI_CONTROL",
                            codepoint=f"U+{ord(ch):04X}",
                            detail="Bidirectional formatting control character stripped.",
                        )
                    )
                    continue
            elif ch in ZERO_WIDTH_CHARS:
                if self.policy.block_zero_width:
                    findings.append(
                        GlyphFinding(
                            category="ZERO_WIDTH_STEALTH",
                            codepoint=f"U+{ord(ch):04X}",
                            detail="Invisible zero-width character stripped.",
                        )
                    )
                    continue
            cleaned_chars.append(ch)

        sanitized = "".join(cleaned_chars)

        if self.policy.detect_mixed_homoglyphs:
            for token_match in TOKEN_PATTERN.finditer(sanitized):
                tok = token_match.group(0)
                has_ascii = any("A" <= c <= "Z" or "a" <= c <= "z" for c in tok)
                if not has_ascii:
                    continue
                for c in tok:
                    if c in CYRILLIC_CONFUSABLES:
                        findings.append(
                            GlyphFinding(
                                category="HOMOGLYPH_MIXED_SCRIPT",
                                codepoint=f"U+{ord(c):04X}",
                                detail=f"Token '{tok}' mixes Latin ASCII with Cyrillic lookalike '{c}'.",
                            )
                        )
                        break

        return GlyphScanReport(
            safe=len(findings) == 0,
            sanitized_text=sanitized,
            findings=findings,
        )
