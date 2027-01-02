from src.enterprise.obsidian_lock.cache import FencingTokenRegistry
from src.enterprise.obsidian_lock.models import LockPolicy
from src.enterprise.obsidian_lock.service import ObsidianLockService


def test_obsidian_exclusive_contention_and_owner_release():
    service = ObsidianLockService()
    acq_a = service.acquire("workspace:repo", owner="agent-a", mode="exclusive", now=100.0)
    blocked_b = service.acquire("workspace:repo", owner="agent-b", mode="exclusive", now=105.0)
    wrong_release = service.release("workspace:repo", owner="agent-b")

    assert acq_a.acquired is True
    assert acq_a.fencing_token == 1
    assert blocked_b.acquired is False
    assert wrong_release is False
    assert service.is_locked("workspace:repo", now=106.0) is True

    assert service.release("workspace:repo", owner="agent-a", fencing_token=acq_a.fencing_token) is True
    assert service.is_locked("workspace:repo", now=107.0) is False

    acq_b = service.acquire("workspace:repo", owner="agent-b", mode="exclusive", now=108.0)
    assert acq_b.acquired is True
    assert acq_b.fencing_token == 2


def test_obsidian_shared_reads_stack_and_ttl_expires():
    service = ObsidianLockService(LockPolicy(default_ttl_seconds=10.0, max_ttl_seconds=30.0))
    r1 = service.acquire("src/app.py", owner="reader-1", mode="shared", now=10.0)
    r2 = service.acquire("src/app.py", owner="reader-2", mode="shared", now=12.0)
    writer_blocked = service.acquire("src/app.py", owner="writer-1", mode="exclusive", now=15.0)

    assert r1.acquired is True and r2.acquired is True
    assert writer_blocked.acquired is False

    # Past 12.0 + 10.0 TTL, stale shared leases expire automatically
    writer_after_ttl = service.acquire("src/app.py", owner="writer-1", mode="exclusive", now=25.0)
    assert writer_after_ttl.acquired is True


def test_fencing_token_registry_rejects_stale_tokens():
    reg = FencingTokenRegistry(max_resources=2)
    assert reg.accept_token("res-1", 5) is True
    assert reg.accept_token("res-1", 4) is False
    assert reg.accept_token("res-1", 5) is False
    assert reg.accept_token("res-2", 1) is True
    assert reg.accept_token("res-3", 1) is True
    assert reg.highest_token("res-1") == 0
    assert reg.highest_token("res-2") == 1
