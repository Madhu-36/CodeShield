import pytest
from src.enterprise.vault_lease.cache import ActiveLeaseIndex
from src.enterprise.vault_lease.models import LeasePolicy
from src.enterprise.vault_lease.service import VaultLeaseService


def test_vault_lease_validates_within_ttl_and_caps_max_ttl():
    service = VaultLeaseService(LeasePolicy(max_ttl_seconds=120, max_active_leases=3))
    lease = service.issue_lease("agent-01", "tier2:sandbox_write", ttl_seconds=900, now=1000.0)

    assert lease.expires_at == 1120.0
    check = service.verify_lease(lease.lease_id, "tier2:sandbox_write", now=1050.0)
    assert check.valid is True
    assert check.remaining_seconds == 70.0


def test_vault_lease_rejects_expired_and_scope_mismatch():
    service = VaultLeaseService()
    lease = service.issue_lease("agent-01", "tier2:pytest", ttl_seconds=30, now=100.0)

    wrong_scope = service.verify_lease(lease.lease_id, "tier3:git_push", now=110.0)
    expired = service.verify_lease(lease.lease_id, "tier2:pytest", now=131.0)

    assert wrong_scope.valid is False
    assert "Scope mismatch" in wrong_scope.reason
    assert expired.valid is False
    assert "expired" in expired.reason.lower()


def test_vault_lease_revocation_and_max_active_quota():
    service = VaultLeaseService(LeasePolicy(max_ttl_seconds=60, max_active_leases=1))
    l1 = service.issue_lease("agent-01", "tier2:pytest", ttl_seconds=60, now=500.0)

    with pytest.raises(ValueError):
        service.issue_lease("agent-02", "tier2:pytest", ttl_seconds=60, now=505.0)

    assert service.revoke_lease(l1.lease_id) is True
    assert service.verify_lease(l1.lease_id, "tier2:pytest", now=506.0).valid is False
    l2 = service.issue_lease("agent-02", "tier2:pytest", ttl_seconds=60, now=507.0)
    assert service.verify_lease(l2.lease_id, "tier2:pytest", now=510.0).valid is True


def test_active_lease_index_sweep():
    idx = ActiveLeaseIndex()
    idx.track("l1", 100.0)
    idx.track("l2", 200.0)
    evicted = idx.sweep_expired(150.0)
    assert evicted == 1
    assert len(idx) == 1
