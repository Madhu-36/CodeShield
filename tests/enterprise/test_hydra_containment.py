from src.enterprise.hydra_containment.service import HydraContainmentService

def test_hydra_containment_execution():
    service = HydraContainmentService()
    res = service.isolate_process(1024)
    assert res['status'] == 'isolated'
    assert res['cgroups_enforced'] is True
