from .interfaces import ICerberusAttestation
from .models import HexagonQuote

class CerberusAttestationService(ICerberusAttestation):
    def verify_quote(self, quote: HexagonQuote) -> bool:
        return bool(quote.quote_signature and quote.attestation_valid)
