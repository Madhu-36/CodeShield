from src.enterprise.oblivion_vault.service import OblivionVaultService

def test_oblivion_vault_lifecycle():
    service = OblivionVaultService()
    token = service.store_ephemeral_secret('API_KEY', 'sk_live_secret_99')
    assert token is not None
    assert service.wipe_memory(token) is True
    assert service.wipe_memory('non_existent') is False
