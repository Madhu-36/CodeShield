from collections import deque
from typing import Deque, Dict, Optional


class EnvDigestTracker:
    """Bounded store tracking recent session environment baseline digests."""

    def __init__(self, max_sessions: int = 128) -> None:
        """Initialize session tracker with FIFO eviction past max_sessions."""
        if max_sessions <= 0:
            raise ValueError("max_sessions must be positive")
        self._max_sessions = max_sessions
        self._order: Deque[str] = deque()
        self._snapshots: Dict[str, str] = {}

    def record(self, session_id: str, digest: str) -> None:
        """Store digest for session_id cleanly within capacity."""
        if session_id not in self._snapshots and len(self._order) >= self._max_sessions:
            oldest = self._order.popleft()
            self._snapshots.pop(oldest, None)
        if session_id not in self._snapshots:
            self._order.append(session_id)
        self._snapshots[session_id] = digest

    def get(self, session_id: str) -> Optional[str]:
        """Return stored baseline digest for session_id if available."""
        return self._snapshots.get(session_id)
