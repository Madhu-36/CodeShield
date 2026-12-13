from src.enterprise.entropy_warden.cache import entropy_score_cache
from src.enterprise.entropy_warden.service import EntropyWardenService


def test_entropy_calculates_low_vs_high_entropy_accurately():
    low = EntropyWardenService.shannon_entropy("aaaaaaaaaaaaaaaaaaaaaaaa")
    hex_digest = EntropyWardenService.shannon_entropy("0123456789abcdef" * 4)
    random_secret = EntropyWardenService.shannon_entropy("rK9xP2mQ7zL4wN8vB3cF6hJ1tY5uG0")

    assert low == 0.0
    assert hex_digest <= 4.0
    assert random_secret > 4.5


def test_entropy_masks_high_entropy_secret_without_corrupting_normal_text():
    service = EntropyWardenService()
    secret = "rK9xP2mQ7zL4wN8vB3cF6hJ1tY5uG0aD"
    log_line = f"DEBUG token={secret} module=SecurityPipelineReport"

    report = service.scan_and_redact(log_line)
    assert report.has_suspicious_tokens is True
    assert report.high_entropy_count == 1
    assert secret not in report.redacted_text
    assert "[REDACTED:HIGH_ENTROPY]" in report.redacted_text
    assert "SecurityPipelineReport" in report.redacted_text


def test_entropy_ignores_urls_and_existing_redacted_markers():
    service = EntropyWardenService()
    text = "Fetch https://api.github.com/repos/Madhu-36/CodeShield [REDACTED:AWS_ACCESS_KEY]"
    report = service.scan_and_redact(text)

    assert report.has_suspicious_tokens is False
    assert report.redacted_text == text


def test_entropy_cache_hits():
    @entropy_score_cache(maxsize=32)
    def score(tok: str) -> float:
        return EntropyWardenService.shannon_entropy(tok)

    sample = "x9K2mP7qZ4wN8vB3cF6hJ1tY5uG0aD11"
    assert score(sample) > 4.3
    assert score(sample) > 4.3
    assert score.cache_info().hits == 1
