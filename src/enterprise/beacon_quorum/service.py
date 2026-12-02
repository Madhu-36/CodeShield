import hashlib
import hmac
import time
from typing import Dict, Optional, Set
from .interfaces import IBeaconQuorum
from .models import QuorumDecision, QuorumPolicy, SignerApproval


class BeaconQuorumService(IBeaconQuorum):
    """Coordinates M-of-N cryptographic approvals with replay and TTL enforcement."""

    def __init__(self, policy: Optional[QuorumPolicy] = None) -> None:
        """Initialize the quorum coordinator with a policy threshold and trusted signers."""
        self.policy = policy or QuorumPolicy()
        self._requests: Dict[str, str] = {}
        self._votes: Dict[str, Set[str]] = {}
        self._used_signatures: Set[str] = set()

    @staticmethod
    def compute_signature(request_id: str, signer_id: str, action_digest: str) -> str:
        """Derive the deterministic SHA-256 signature binding request, signer, and action."""
        payload = f"{request_id}:{signer_id}:{action_digest}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def register_request(self, request_id: str, command: str) -> str:
        """Register a Tier 3 action and return its canonical SHA-256 action digest."""
        digest = hashlib.sha256(command.encode("utf-8")).hexdigest()
        self._requests[request_id] = digest
        self._votes.setdefault(request_id, set())
        return digest

    def submit_approval(self, approval: SignerApproval) -> QuorumDecision:
        """Validate signer identity, signature integrity, TTL, and duplicate votes."""
        req_id = approval.request_id
        if req_id not in self._requests:
            return self._decision(req_id, "UNKNOWN_REQUEST")

        if approval.signer_id not in self.policy.trusted_signers:
            return self._decision(req_id, "UNTRUSTED_SIGNER")

        issued_at = approval.issued_at if approval.issued_at is not None else time.time()
        if abs(time.time() - issued_at) > self.policy.ttl_seconds:
            return self._decision(req_id, "EXPIRED_APPROVAL")

        expected_sig = self.compute_signature(req_id, approval.signer_id, self._requests[req_id])
        if not hmac.compare_digest(expected_sig, approval.signature):
            return self._decision(req_id, "INVALID_SIGNATURE")

        if approval.signature in self._used_signatures or approval.signer_id in self._votes[req_id]:
            return self._decision(req_id, "DUPLICATE_OR_REPLAY_REJECTED")

        self._used_signatures.add(approval.signature)
        self._votes[req_id].add(approval.signer_id)
        return self.evaluate_quorum(req_id)

    def evaluate_quorum(self, request_id: str) -> QuorumDecision:
        """Return whether distinct trusted approvals satisfy the M-of-N policy threshold."""
        count = len(self._votes.get(request_id, set()))
        reached = count >= self.policy.required_approvals
        status = "QUORUM_GRANTED" if reached else "PENDING_QUORUM"
        return QuorumDecision(
            request_id=request_id,
            approvals_collected=count,
            required_approvals=self.policy.required_approvals,
            quorum_reached=reached,
            status=status,
        )

    def _decision(self, request_id: str, status: str) -> QuorumDecision:
        """Build a QuorumDecision snapshot preserving the current vote count."""
        count = len(self._votes.get(request_id, set()))
        return QuorumDecision(
            request_id=request_id,
            approvals_collected=count,
            required_approvals=self.policy.required_approvals,
            quorum_reached=count >= self.policy.required_approvals,
            status=status,
        )
