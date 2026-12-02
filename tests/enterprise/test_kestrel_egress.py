from src.enterprise.kestrel_egress.cache import egress_decision_cache
from src.enterprise.kestrel_egress.models import EgressPolicyConfig
from src.enterprise.kestrel_egress.service import KestrelEgressService


def test_kestrel_allows_public_https():
    service = KestrelEgressService()
    verdict = service.evaluate_target("https://api.github.com/repos/Madhu-36/CodeShield")
    assert verdict.allowed is True
    assert verdict.hostname == "api.github.com"


def test_kestrel_blocks_ssrf_metadata_and_loopback():
    service = KestrelEgressService()
    meta = service.evaluate_target("http://169.254.169.254/latest/meta-data/")
    loop = service.evaluate_target("http://127.0.0.1:8080/admin")
    local_host = service.evaluate_target("http://localhost:8000/secrets")

    assert meta.allowed is False
    assert loop.allowed is False
    assert local_host.allowed is False


def test_kestrel_blocks_unsafe_scheme_and_empty_target():
    service = KestrelEgressService()
    assert service.evaluate_target("file:///etc/passwd").allowed is False
    assert service.evaluate_target("   ").allowed is False


def test_kestrel_allowlist_and_cache():
    cfg = EgressPolicyConfig(allowed_domains=["pypi.org", "github.com"])
    service = KestrelEgressService(config=cfg)

    @egress_decision_cache(maxsize=16)
    def cached_check(url: str) -> bool:
        return service.evaluate_target(url).allowed

    assert cached_check("https://pypi.org/simple/pydantic/") is True
    assert cached_check("https://pypi.org/simple/pydantic/") is True
    assert cached_check("https://example.org/payload") is False
    assert cached_check.cache_info().hits >= 1
