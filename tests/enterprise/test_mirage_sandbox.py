from src.enterprise.mirage_sandbox.cache import overlay_digest_cache
from src.enterprise.mirage_sandbox.models import OverlayConfig, WriteOperation
from src.enterprise.mirage_sandbox.service import MirageSandboxService


def test_mirage_approves_clean_overlay_batch():
    service = MirageSandboxService()
    ops = [
        WriteOperation(path="src/new_helper.py", content="def add(a, b): return a + b\n"),
        WriteOperation(path="src/existing.py", content="x = 2\n", previous_sha256="abc"),
    ]
    report = service.preview_batch(ops)
    assert report.approved is True
    assert report.files_added == 1
    assert report.files_modified == 1
    assert report.bytes_delta > 0


def test_mirage_blocks_protected_globs():
    service = MirageSandboxService()
    ops = [
        WriteOperation(path="pyproject.toml", content="[project]\nname='hacked'\n", previous_sha256="123"),
        WriteOperation(path=".github/workflows/ci.yml", content="name: broken\n", previous_sha256="456"),
    ]
    report = service.preview_batch(ops)
    assert report.approved is False
    assert len(report.blocked_paths) == 2


def test_mirage_enforces_batch_file_and_byte_limits():
    service = MirageSandboxService(OverlayConfig(max_files_per_batch=1, max_total_bytes=128))
    too_many = service.preview_batch([WriteOperation(path="a.py", content="1"), WriteOperation(path="b.py", content="2")])
    too_large = service.preview_batch([WriteOperation(path="a.py", content="x" * 200)])

    assert too_many.approved is False
    assert too_large.approved is False


def test_mirage_cache_hits():
    @overlay_digest_cache(maxsize=16)
    def batch_key_check(path: str) -> bool:
        return MirageSandboxService().preview_batch([WriteOperation(path=path, content="ok")]).approved

    assert batch_key_check("src/app.py") is True
    assert batch_key_check("src/app.py") is True
    assert batch_key_check.cache_info().hits == 1
