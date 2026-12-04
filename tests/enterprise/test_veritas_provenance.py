from src.enterprise.veritas_provenance.cache import DigestMemoizer
from src.enterprise.veritas_provenance.service import VeritasProvenanceService


def test_veritas_attest_and_verify_roundtrip():
    service = VeritasProvenanceService(signing_secret=b"unit-test-secret")
    payload = b"def secure_handler(): return True\n"
    att = service.create_attestation("src/handler.py", payload, session_id="sess-01")

    res = service.verify_attestation(payload, att)
    assert res.verified is True
    assert "SLSA Level 3" in res.reason


def test_veritas_rejects_modified_bytes():
    service = VeritasProvenanceService(signing_secret=b"unit-test-secret")
    att = service.create_attestation("src/handler.py", b"original", session_id="sess-01")

    res = service.verify_attestation(b"tampered", att)
    assert res.verified is False
    assert "digest" in res.reason.lower()


def test_veritas_rejects_tampered_signature_or_builder():
    service = VeritasProvenanceService(signing_secret=b"unit-test-secret")
    payload = b"clean-artifact"
    att = service.create_attestation("dist/pkg.whl", payload, session_id="sess-02")

    bad_sig = att.model_copy(update={"signature": "f" * 64})
    bad_builder = att.model_copy(update={"builder_id": "rogue-builder"})

    assert service.verify_attestation(payload, bad_sig).verified is False
    assert service.verify_attestation(payload, bad_builder).verified is False


def test_digest_memoizer_fifo_eviction():
    memo = DigestMemoizer(max_entries=2)
    memo.mark_verified("d1")
    memo.mark_verified("d2")
    assert memo.is_verified("d1") is True
    memo.mark_verified("d3")
    assert memo.is_verified("d1") is False
    assert memo.is_verified("d2") is True
    assert memo.is_verified("d3") is True
