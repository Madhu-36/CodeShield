from abc import ABC, abstractmethod
from typing import Dict, Any
from .models import BastionRouteConfig

class IBastionGateway(ABC):
    @abstractmethod
    def route_agent_traffic(self, agent_id: str, payload_size_kb: int) -> Dict[str, Any]:
        pass
