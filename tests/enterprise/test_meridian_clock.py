from src.enterprise.meridian_clock.cache import DeviceWatermarkStore
from src.enterprise.meridian_clock.models import ClockPolicy
from src.enterprise.meridian_clock.service import MeridianClockService


def test_meridian_accepts_advancing_sequence_within_skew():
    service = MeridianClockService(ClockPolicy(max_past_skew_seconds=30.0, max_future_skew_seconds=2.0))
    v1 = service.validate_ticket("iqoo-12", issued_at=1000.0, sequence_no=1, now=1005.0)
    v2 = service.validate_ticket("iqoo-12", issued_at=1006.0, sequence_no=2, now=1006.0)

    assert v1.accepted is True
    assert v2.accepted is True
    assert v2.sequence_no == 2


def test_meridian_rejects_future_past_skew_and_rollbacks():
    service = MeridianClockService(ClockPolicy(max_past_skew_seconds=30.0, max_future_skew_seconds=2.0))
    assert service.validate_ticket("iqoo-12", issued_at=1000.0, sequence_no=10, now=1000.0).accepted is True

    future_skew = service.validate_ticket("iqoo-12", issued_at=1020.0, sequence_no=11, now=1005.0)
    stale = service.validate_ticket("iqoo-12", issued_at=950.0, sequence_no=12, now=1005.0)
    replay_seq = service.validate_ticket("iqoo-12", issued_at=1005.0, sequence_no=10, now=1005.0)
    rollback_seq = service.validate_ticket("iqoo-12", issued_at=1005.0, sequence_no=8, now=1005.0)

    assert future_skew.accepted is False
    assert stale.accepted is False
    assert replay_seq.accepted is False
    assert rollback_seq.accepted is False


def test_meridian_isolates_devices():
    service = MeridianClockService()
    assert service.validate_ticket("dev-a", issued_at=500.0, sequence_no=5, now=500.0).accepted is True
    assert service.validate_ticket("dev-b", issued_at=500.0, sequence_no=1, now=500.0).accepted is True


def test_device_watermark_store_bounded_lru():
    store = DeviceWatermarkStore(max_devices=2)
    assert store.advance("d1", 1) is True
    assert store.advance("d1", 1) is False
    assert store.advance("d2", 2) is True
    assert store.advance("d3", 1) is True
    assert store.get_watermark("d1") == 0
    assert store.get_watermark("d2") == 2
