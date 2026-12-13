from src.enterprise.anchor_env.cache import EnvDigestTracker
from src.enterprise.anchor_env.service import AnchorEnvService


def test_anchor_env_detects_linker_hijack_and_drift():
    service = AnchorEnvService()
    clean_env = {"PATH": "/usr/bin", "HOME": "/home/dev", "CODESHIELD_MODE": "strict"}
    baseline = service.capture_baseline(clean_env)

    assert service.audit_env(clean_env, baseline=baseline).safe is True

    hijacked = {**clean_env, "LD_PRELOAD": "/tmp/evil.so"}
    hijack_report = service.audit_env(hijacked, baseline=baseline)
    assert hijack_report.safe is False
    assert "LD_PRELOAD" in hijack_report.hijack_detected

    drifted = {"PATH": "/tmp/attacker:/usr/bin", "HOME": "/home/dev", "CODESHIELD_MODE": "strict"}
    drift_report = service.audit_env(drifted, baseline=baseline)
    assert drift_report.safe is False
    assert "PATH" in drift_report.drifted_keys


def test_anchor_env_scans_inline_command_hijack():
    service = AnchorEnvService()
    unsafe = service.scan_command_env("LD_PRELOAD=/tmp/hook.so ls -la")
    bash_env = service.scan_command_env("BASH_ENV=/tmp/payload.sh pytest tests/")
    safe_cmd = service.scan_command_env("PYTHONPATH=. pytest tests/test_policy.py")

    assert unsafe.safe is False
    assert unsafe.hijack_detected == ["LD_PRELOAD"]
    assert bash_env.safe is False
    assert bash_env.hijack_detected == ["BASH_ENV"]
    assert safe_cmd.safe is True


def test_env_digest_tracker_eviction():
    tracker = EnvDigestTracker(max_sessions=2)
    tracker.record("s1", "h1")
    tracker.record("s2", "h2")
    assert tracker.get("s1") == "h1"
    tracker.record("s3", "h3")
    assert tracker.get("s1") is None
    assert tracker.get("s2") == "h2"
    assert tracker.get("s3") == "h3"
