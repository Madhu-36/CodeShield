from typing import List
from pydantic import BaseModel, Field


class GlyphPolicy(BaseModel):
    """Detection toggles for suspicious Unicode controls and homoglyphs."""

    block_bidi_controls: bool = True
    block_zero_width: bool = True
    detect_mixed_homoglyphs: bool = True


class GlyphFinding(BaseModel):
    """Describes a detected Unicode spoofing or hidden prompt-injection anomaly."""

    category: str
    codepoint: str
    detail: str


class GlyphScanReport(BaseModel):
    """Sanitization verdict and cleaned text output for scanned code/prompts."""

    safe: bool
    sanitized_text: str
    findings: List[GlyphFinding] = Field(default_factory=list)
