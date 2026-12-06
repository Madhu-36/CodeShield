from src.enterprise.siren_telemetry.cache import AlertCooldownCache
from src.enterprise.siren_telemetry.models import SecuritySignal
from src.enterprise.siren_telemetry.service import SirenTelemetryService


def test_siren_escalates_across_postures():
    service = SirenTelemetryService(window_seconds=120)

    s1 = service.ingest(SecuritySignal(event_type="TIER3_DENIED", source_module="policy", timestamp=1000.0))
    assert s1.posture == "NOMINAL"
    assert s1.window_score == 30
    assert s1.lockdown_active is False

    s2 = service.ingest(SecuritySignal(event_type="SSRF_BLOCKED", source_module="kestrel", timestamp=1020.0))
    assert s2.posture == "ELEVATED"
    assert s2.window_score == 75

    s3 = service.ingest(SecuritySignal(event_type="TYPOSQUAT_ALERT", source_module="talon", timestamp=1040.0))
    assert s3.posture == "LOCKDOWN"
    assert s3.window_score == 115
    assert s3.lockdown_active is True


def test_siren_prunes_expired_signals_over_sliding_window():
    service = SirenTelemetryService(window_seconds=60)
    service.ingest(SecuritySignal(event_type="CANARY_BREACH", source_module="canary", timestamp=100.0))
    assert service.evaluate_posture(now=120.0).posture == "LOCKDOWN"

    # Past 60-second sliding window, signal decays cleanly back to NOMINAL
    later = service.evaluate_posture(now=200.0)
    assert later.posture == "NOMINAL"
    assert later.active_signals == 0
    assert later.lockdown_active is False


def test_siren_unknown_event_uses_baseline_weight():
    service = SirenTelemetryService(window_seconds=60)
    state = service.ingest(SecuritySignal(event_type="CUSTOM_PROBE", source_module="cli", timestamp=50.0))
    assert state.window_score == 10
    assert state.posture == "NOMINAL"


def test_alert_cooldown_cache_suppresses_floods():
    cache = AlertCooldownCache(cooldown_seconds=30.0)
    assert cache.should_emit("SSRF_BLOCKED", now=100.0) is True
    assert cache.should_emit("SSRF_BLOCKED", now=115.0) is False
    assert cache.should_emit("SSRF_BLOCKED", now=135.0) is True
