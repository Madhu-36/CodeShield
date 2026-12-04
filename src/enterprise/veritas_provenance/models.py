from pydantic import BaseModel, Field


class ProvenanceAttestation(BaseModel):
    """Signed provenance statement binding an artifact digest to a builder session."""

    artifact_path: str
    sha256_digest: str
    builder_id: str
    session_id: str
    signature: str
    slsa_level: int = Field(default=3, ge=1, le=4)


class VerificationResult(BaseModel):
    """Outcome of verifying artifact bytes against a provenance attestation."""

    artifact_path: str
    verified: bool
    reason: str
