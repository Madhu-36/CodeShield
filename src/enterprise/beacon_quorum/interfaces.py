from abc import ABC, abstractmethod
from .models import QuorumDecision, SignerApproval


class IBeaconQuorum(ABC):
    """Abstract consensus contract for multi-device hardware approvals."""

    @abstractmethod
    def submit_approval(self, approval: SignerApproval) -> QuorumDecision:
        """Validate and record a hardware signer vote for an action request."""
        raise NotImplementedError

    @abstractmethod
    def evaluate_quorum(self, request_id: str) -> QuorumDecision:
        """Inspect current consensus state for a pending request identifier."""
        raise NotImplementedError
