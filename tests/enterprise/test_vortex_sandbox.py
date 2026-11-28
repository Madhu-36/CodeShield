from src.enterprise.vortex_sandbox.service import VortexSandboxService

def test_vortex_wasm_execution():
    sandbox = VortexSandboxService()
    res_ok = sandbox.execute_wasm('hash_abc', 50000)
    assert res_ok['status'] == 'SUCCESS'
    assert res_ok['executed'] is True
    res_fail = sandbox.execute_wasm('hash_xyz', 9999999)
    assert res_fail['status'] == 'OOM_GAS_EXCEEDED'
