from src.enterprise.polaris_tracer.service import PolarisTracerService

def test_polaris_syscall_interception():
    tracer = PolarisTracerService()
    evt_safe = tracer.record_syscall(101, 'read', '/etc/hosts')
    assert evt_safe.blocked is False
    evt_danger = tracer.record_syscall(102, 'unlink', '/etc/passwd')
    assert evt_danger.blocked is True
    assert evt_danger.severity == 'HIGH'
