from pydantic import BaseModel, Field
from typing import List, Optional

class BastionRouteConfig(BaseModel):
    agent_id: str
    mtls_enabled: bool = True
    allowed_ingress_ports: List[int] = Field(default_factory=lambda: [8000, 8443])
    cipher_suite: str = 'TLS_AES_256_GCM_SHA384'
