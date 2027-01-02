from pathlib import Path
from src.enterprise.halcyon_sbom.cache import ManifestFingerprintCache
from src.enterprise.halcyon_sbom.models import SbomPolicy
from src.enterprise.halcyon_sbom.service import HalcyonSBOMService


def test_halcyon_audits_pyproject_deterministically(tmp_path: Path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project]\nname = "demo"\ndependencies = ["pydantic>=2.0.0", "fastapi[standard]>=0.100.0", "uvicorn>=0.23.0"]\n',
        encoding="utf-8",
    )

    service = HalcyonSBOMService()
    r1 = service.audit_pyproject(str(pyproject))
    r2 = service.audit_pyproject(str(pyproject))

    assert r1.compliant is True
    assert r1.total_components == 3
    assert r1.bom_sha256 == r2.bom_sha256
    assert r1.components[0].name == "fastapi"
    assert r1.components[0].version_spec == ">=0.100.0"


def test_halcyon_blocks_copyleft_and_strict_unknown_licenses():
    service = HalcyonSBOMService(SbomPolicy(allow_unknown_licenses=False))
    report = service.audit_dependencies(
        ["pydantic>=2.0.0", "copyleft-lib==1.0.0", "unverified-lib==0.1.0"],
        license_overrides={"copyleft-lib": "GPL-3.0-only"},
    )
    assert report.compliant is False
    assert len(report.violations) == 2


def test_halcyon_manifest_cache_eviction():
    service = HalcyonSBOMService()
    sample_report = service.audit_dependencies(["pydantic>=2.0.0"])
    cache = ManifestFingerprintCache(max_manifests=2)

    cache.put("h1", sample_report)
    cache.put("h2", sample_report)
    assert cache.get("h1") is not None
    cache.put("h3", sample_report)
    assert len(cache) == 2
    assert cache.get("h2") is None
    assert cache.get("h1") is not None
