from typing import Dict, Any
from .interfaces import IVortexSandbox
from .models import VortexGasConfig

class VortexSandboxService(IVortexSandbox):
    def __init__(self, config: VortexGasConfig = None):
        self.config = config or VortexGasConfig()

    def execute_wasm(self, bytecode_hash: str, gas_limit: int) -> Dict[str, Any]:
        if gas_limit > self.config.max_gas_limit:
            return {'status': 'OOM_GAS_EXCEEDED', 'executed': False}
        return {'status': 'SUCCESS', 'executed': True, 'gas_used': int(gas_limit * 0.4)}
