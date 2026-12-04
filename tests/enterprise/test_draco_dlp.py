from src.enterprise.draco_dlp.cache import dlp_pattern_cache
from src.enterprise.draco_dlp.service import DracoDLPService


def test_draco_masks_synthetic_credentials_without_leaking_values():
    service = DracoDLPService()
    aws_dummy = "AKIA" + "TESTDUMMY1234567"
    gh_dummy = "ghp_" + "SyntheticTokenValue123456"
    bearer_dummy = "Bearer " + "synthetic_jwt_token_value"

    raw_log = f"export AWS={aws_dummy}\nexport GH={gh_dummy}\nAuthorization: {bearer_dummy}"
    res = service.scan_and_redact(raw_log)

    assert res.has_leaks is True
    assert res.secrets_found == 3
    assert aws_dummy not in res.redacted_text
    assert gh_dummy not in res.redacted_text
    assert "synthetic_jwt_token_value" not in res.redacted_text
    assert "[REDACTED:AWS_ACCESS_KEY]" in res.redacted_text
    assert "[REDACTED:GITHUB_PAT]" in res.redacted_text
    assert "[REDACTED:AUTH_HEADER]" in res.redacted_text


def test_draco_masks_pem_private_key_block():
    service = DracoDLPService()
    pem = "-----BEGIN " + "PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEF\n-----END " + "PRIVATE KEY-----"
    res = service.scan_and_redact(pem)

    assert res.has_leaks is True
    assert res.redacted_text == "[REDACTED:PEM_PRIVATE_KEY]"


def test_draco_passes_clean_output_unchanged():
    service = DracoDLPService()
    clean = "INFO: Policy Gate verified TIER_1 echo command in 0.4ms."
    res = service.scan_and_redact(clean)

    assert res.has_leaks is False
    assert res.secrets_found == 0
    assert res.redacted_text == clean


def test_draco_cache_hits():
    service = DracoDLPService()

    @dlp_pattern_cache(maxsize=16)
    def scan(line: str) -> bool:
        return service.scan_and_redact(line).has_leaks

    sample = "sk-" + "synthetic_api_key_fixture_01"
    assert scan(sample) is True
    assert scan(sample) is True
    assert scan.cache_info().hits == 1
