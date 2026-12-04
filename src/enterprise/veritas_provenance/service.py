import hashlib
import hmac
from .interfaces import IVeritasProvenance
from .models import ProvenanceAttestation, VerificationResult


class VeritasProvenanceService(IVeritasProvenance):
    """Generates and validates tamper-evident artifact provenance statements."""

    def __init__(self, builder_id: str = "codeshield-npu-sandbox", signing_secret: bytes = b"codeshield-hw-key") -> None:
        """Configure builder identity and hardware-derived HMAC signing key."""
        self.builder_id = builder_id
        self._signing_secret = signing_secret

    @staticmethod
    def digest_bytes(content: bytes) -> str:
        """Compute lowercase SHA-256 hex digest for raw artifact bytes."""
        return hashlib.sha256(content).hexdigest()

    def _sign_statement(self, artifact_path: str, digest: str, builder_id: str, session_id: str) -> str:
        """Compute HMAC-SHA256 over canonical provenance fields."""
        canonical = f"{artifact_path}|{digest}|{builder_id}|{session_id}".encode("utf-8")
        return hmac.new(self._signing_secret, canonical, hashlib.sha256).hexdigest()

    def create_attestation(
        self, artifact_path: str, content: bytes, session_id: str
    ) -> ProvenanceAttestation:
        """Sign an artifact payload and return an immutable ProvenanceAttestation."""
        digest = self.digest_bytes(content)
        signature = self._sign_statement(artifact_path, digest, self.builder_id, session_id)
        return ProvenanceAttestation(
            artifact_path=artifact_path,
            sha256_digest=digest,
            builder_id=self.builder_id,
            session_id=session_id,
            signature=signature,
        )

    def verify_attestation(
        self, content: bytes, attestation: ProvenanceAttestation
    ) -> VerificationResult:
        """Validate payload integrity and provenance signature using constant-time comparison."""
        actual_digest = self.digest_bytes(content)
        if not hmac.compare_digest(actual_digest, attestation.sha256_digest):
            return VerificationResult(
                artifact_path=attestation.artifact_path,
                verified=False,
                reason="Artifact content digest does not match provenance statement.",
            )

        expected_sig = self._sign_statement(
            attestation.artifact_path,
            attestation.sha256_digest,
            attestation.builder_id,
            attestation.session_id,
        )
        if not hmac.compare_digest(expected_sig, attestation.signature):
            return VerificationResult(
                artifact_path=attestation.artifact_path,
                verified=False,
                reason="Provenance signature verification failed; tampering suspected.",
            )

        return VerificationResult(
            artifact_path=attestation.artifact_path,
            verified=True,
            reason=f"Verified SLSA Level {attestation.slsa_level} provenance.",
        )
