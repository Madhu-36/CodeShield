from src.enterprise.quota_governor.cache import BoundedBucketStore
from src.enterprise.quota_governor.models import QuotaPolicy
from src.enterprise.quota_governor.service import QuotaGovernorService


def test_quota_governor_enforces_burst_and_refills():
    service = QuotaGovernorService(QuotaPolicy(capacity=2, refill_per_second=0.5))

    d1 = service.consume("agent-a", now=100.0)
    d2 = service.consume("agent-a", now=100.0)
    d3 = service.consume("agent-a", now=100.0)

    assert d1.allowed is True
    assert d2.allowed is True
    assert d3.allowed is False
    assert d3.retry_after_seconds == 2.0

    # After 2 seconds at 0.5/s, 1 token has replenished
    d4 = service.consume("agent-a", now=102.0)
    assert d4.allowed is True
    assert d4.tokens_remaining == 0.0


def test_quota_governor_isolates_principals():
    service = QuotaGovernorService(QuotaPolicy(capacity=1, refill_per_second=0.0))

    assert service.consume("agent-1", now=10.0).allowed is True
    assert service.consume("agent-1", now=10.0).allowed is False
    assert service.consume("agent-2", now=10.0).allowed is True


def test_bounded_bucket_store_lru_eviction():
    store = BoundedBucketStore(max_principals=2)
    store.put("a", (1.0, 10.0))
    store.put("b", (2.0, 10.0))
    # Touch 'a' so 'b' becomes LRU
    assert store.get("a") == (1.0, 10.0)
    store.put("c", (3.0, 11.0))

    assert len(store) == 2
    assert store.get("b") is None
    assert store.get("a") == (1.0, 10.0)
    assert store.get("c") == (3.0, 11.0)
