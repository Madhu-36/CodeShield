from src.enterprise.phoenix_recovery.service import PhoenixRecoveryService

def test_phoenix_snapshot_and_rollback():
    service = PhoenixRecoveryService()
    snap = service.create_snapshot('snap-001', 42)
    assert snap.rollback_available is True
    assert service.rollback('snap-001') is True
    assert service.rollback('snap-999') is False
