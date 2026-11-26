from src.enterprise.cerberus_attestation.service import CerberusAttestationService
from src.enterprise.cerberus_attestation.models import HexagonQuote

def test_cerberus_quote_verification():
    service = CerberusAttestationService()
    quote = HexagonQuote(device_id='iQOO-12-PRO', quote_signature='SIG_HEXAGON_VALID')
    assert service.verify_quote(quote) is True
