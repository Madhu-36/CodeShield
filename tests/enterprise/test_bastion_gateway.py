from src.enterprise.bastion_gateway.service import BastionGatewayService

def test_bastion_gateway_routing():
    service = BastionGatewayService()
    res_ok = service.route_agent_traffic('agent-01', 256)
    assert res_ok['allowed'] is True
    assert res_ok['status'] == 'ROUTED_MTLS_SECURE'
    res_fail = service.route_agent_traffic('agent-01', 999999)
    assert res_fail['allowed'] is False
