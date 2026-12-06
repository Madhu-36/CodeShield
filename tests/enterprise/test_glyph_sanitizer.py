from src.enterprise.glyph_sanitizer.cache import glyph_scan_cache
from src.enterprise.glyph_sanitizer.service import GlyphSanitizerService


def test_glyph_passes_clean_ascii_source():
    service = GlyphSanitizerService()
    src = "def verify_checksum(value: str) -> bool: return bool(value)"
    report = service.scan_text(src)
    assert report.safe is True
    assert report.sanitized_text == src
    assert report.findings == []


def test_glyph_strips_bidi_trojan_source_override():
    service = GlyphSanitizerService()
    malicious = "access_level = 'user' # \u202e check_admin"
    report = service.scan_text(malicious)
    assert report.safe is False
    assert any(f.category == "BIDI_CONTROL" and f.codepoint == "U+202E" for f in report.findings)
    assert "\u202e" not in report.sanitized_text


def test_glyph_catches_zero_width_and_cyrillic_homoglyph():
    service = GlyphSanitizerService()
    stealth = "run_\u200bsafe()"
    homoglyph = "is_\u0430dmin = True"

    r_stealth = service.scan_text(stealth)
    r_homoglyph = service.scan_text(homoglyph)

    assert r_stealth.safe is False
    assert r_stealth.sanitized_text == "run_safe()"
    assert any(f.category == "ZERO_WIDTH_STEALTH" for f in r_stealth.findings)

    assert r_homoglyph.safe is False
    assert any(f.category == "HOMOGLYPH_MIXED_SCRIPT" and f.codepoint == "U+0430" for f in r_homoglyph.findings)


def test_glyph_cache_hits():
    service = GlyphSanitizerService()

    @glyph_scan_cache(maxsize=16)
    def is_clean(snippet: str) -> bool:
        return service.scan_text(snippet).safe

    assert is_clean("echo hello") is True
    assert is_clean("echo hello") is True
    assert is_clean.cache_info().hits == 1
