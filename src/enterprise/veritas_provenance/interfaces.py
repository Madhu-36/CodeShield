from abc import ABC, abstractmethod
from .models import ProvenanceAttestation, VerificationResult


class IVeritasProvenance(ABC):
    """Contract for generating and verifying cryptographic artifact provenance."""

    @abstractmethod
    def create_attestation(
        self, artifact_path: str, content: bytes, session_id: str
    ) -> ProvenanceAttestation:
        """Create a signed attestation statement for content."""
        raise NotImplementedError

    @abstractmethod
    def verify_attestation(
        self, content: bytes, attestation: ProvenanceAttestation
    ) -> VerificationResult:
        """Verify content digest and signature against attestation."""
        raise NotImplementedError
