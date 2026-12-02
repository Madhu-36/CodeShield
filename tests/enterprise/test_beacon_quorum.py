import time
from src.enterprise.beacon_quorum.cache import ReplayNonceWindow
from src.enterprise.beacon_quorum.models import SignerApproval
from src.enterprise.beacon_quorum.service import BeaconQuorumService


def test_beacon_quorum_reaches_2_of_3_consensus():
    service = BeaconQuorumService()
    digest = service.register_request("req-42", "git push origin release")

    sig1 = service.compute_signature("req-42", "iqoo-npu-key", digest)
    d1 = service.submit_approval(
        SignerApproval(request_id="req-42", signer_id="iqoo-npu-key", action_digest=digest, signature=sig1)
    )
    assert d1.quorum_reached is False
    assert d1.status == "PENDING_QUORUM"

    sig2 = service.compute_signature("req-42", "workstation-hw-key", digest)
    d2 = service.submit_approval(
        SignerApproval(request_id="req-42", signer_id="workstation-hw-key", action_digest=digest, signature=sig2)
    )
    assert d2.quorum_reached is True
    assert d2.approvals_collected == 2
    assert d2.status == "QUORUM_GRANTED"


def test_beacon_rejects_duplicates_untrusted_expired_and_tampered():
    service = BeaconQuorumService()
    digest = service.register_request("req-99", "kubectl delete pod worker")

    sig_iqoo = service.compute_signature("req-99", "iqoo-npu-key", digest)
    service.submit_approval(
        SignerApproval(request_id="req-99", signer_id="iqoo-npu-key", action_digest=digest, signature=sig_iqoo)
    )

    dup = service.submit_approval(
        SignerApproval(request_id="req-99", signer_id="iqoo-npu-key", action_digest=digest, signature=sig_iqoo)
    )
    assert dup.status == "DUPLICATE_OR_REPLAY_REJECTED"

    untrusted = service.submit_approval(
        SignerApproval(request_id="req-99", signer_id="rogue-key", action_digest=digest, signature=sig_iqoo)
    )
    assert untrusted.status == "UNTRUSTED_SIGNER"

    sig_ws = service.compute_signature("req-99", "workstation-hw-key", digest)
    expired = service.submit_approval(
        SignerApproval(
            request_id="req-99",
            signer_id="workstation-hw-key",
            action_digest=digest,
            signature=sig_ws,
            issued_at=time.time() - 600,
        )
    )
    assert expired.status == "EXPIRED_APPROVAL"

    tampered = service.submit_approval(
        SignerApproval(
            request_id="req-99",
            signer_id="workstation-hw-key",
            action_digest=digest,
            signature="0" * 64,
        )
    )
    assert tampered.status == "INVALID_SIGNATURE"
    assert tampered.quorum_reached is False


def test_replay_nonce_window_eviction():
    window = ReplayNonceWindow(capacity=2)
    assert window.record_once("n1") is True
    assert window.record_once("n1") is False
    assert window.record_once("n2") is True
    assert window.record_once("n3") is True
    assert len(window) == 2
    assert window.record_once("n1") is True
