from typing import Dict, Any
from .interfaces import IBastionGateway
from .models import BastionRouteConfig

class BastionGatewayService(IBastionGateway):
    def __init__(self, config: BastionRouteConfig = None):
        self.config = config or BastionRouteConfig(agent_id='agent-primary')

    def route_agent_traffic(self, agent_id: str, payload_size_kb: int) -> Dict[str, Any]:
        if payload_size_kb > 10240:
            return {'status': 'REJECTED_PAYLOAD_TOO_LARGE', 'allowed': False}
        return {'status': 'ROUTED_MTLS_SECURE', 'allowed': True, 'agent_id': agent_id}
