from src.enterprise.argus_sentinel.service import ArgusSentinelService

def test_argus_anomaly_detection():
    service = ArgusSentinelService()
    res_normal = service.inspect_process_tree('python', 3)
    assert res_normal.quarantined is False
    res_anomaly = service.inspect_process_tree('bash', 100)
    assert res_anomaly.quarantined is True
    assert res_anomaly.suspicion_score > 90.0
