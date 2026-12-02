from src.enterprise.talon_guard.cache import package_score_cache
from src.enterprise.talon_guard.models import PackageAuditConfig
from src.enterprise.talon_guard.service import TalonGuardService


def test_talon_allows_valid_pinned_package():
    service = TalonGuardService()
    report = service.inspect_package("requests==2.32.3", ecosystem="pypi")
    assert report.approved is True
    assert report.pinned is True
    assert report.risk_level == "LOW"


def test_talon_detects_typosquatting_pypi_and_npm():
    service = TalonGuardService()
    pypi_typo = service.inspect_package("reqeusts==2.32.0", ecosystem="pypi")
    npm_typo = service.inspect_package("expres", ecosystem="npm")

    assert pypi_typo.approved is False
    assert pypi_typo.similar_to == "requests"
    assert npm_typo.approved is False
    assert npm_typo.similar_to == "express"


def test_talon_parses_scoped_npm_and_strict_pinning():
    strict_cfg = PackageAuditConfig(require_pinned_version=True)
    service = TalonGuardService(config=strict_cfg)

    scoped_pinned = service.inspect_package("@types/node@20.0.0", ecosystem="npm")
    unpinned_pkg = service.inspect_package("fastapi", ecosystem="pypi")
    blocked_pkg = service.inspect_package("malicious-demo-pkg", ecosystem="pypi")

    assert scoped_pinned.approved is True
    assert scoped_pinned.package_name == "@types/node"
    assert unpinned_pkg.approved is False
    assert unpinned_pkg.risk_level == "MEDIUM"
    assert blocked_pkg.approved is False
    assert blocked_pkg.risk_level == "CRITICAL"


def test_talon_cache_hits():
    service = TalonGuardService()

    @package_score_cache(maxsize=32)
    def audit(spec: str) -> bool:
        return service.inspect_package(spec).approved

    assert audit("pydantic==2.10.0") is True
    assert audit("pydantic==2.10.0") is True
    assert audit.cache_info().hits == 1
