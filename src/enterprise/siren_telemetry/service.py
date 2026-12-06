import time
from collections import deque
from typing import Deque, Dict, Optional
from .interfaces import ISirenTelemetry
from .models import PostureState, SecuritySignal
from .rules import DEFAULT_SIGNAL_WEIGHTS, ELEVATED_THRESHOLD, LOCKDOWN_THRESHOLD


class SirenTelemetryService(ISirenTelemetry):
    """Correlates recent security events to trigger automated lockdown escalation."""

    def __init__(
        self,
        window_seconds: int = 300,
        weights: Optional[Dict[str, int]] = None,
        elevated_threshold: int = ELEVATED_THRESHOLD,
        lockdown_threshold: int = LOCKDOWN_THRESHOLD,
    ) -> None:
        """Initialize correlation window, rule weights, and escalation thresholds."""
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        self.window_seconds = window_seconds
        self.weights = weights or dict(DEFAULT_SIGNAL_WEIGHTS)
        self.elevated_threshold = elevated_threshold
        self.lockdown_threshold = lockdown_threshold
        self._signals: Deque[SecuritySignal] = deque()

    def _prune_old(self, current_time: float) -> None:
        """Discard signals older than window_seconds relative to current_time."""
        cutoff = current_time - self.window_seconds
        while self._signals and self._signals[0].timestamp < cutoff:
            self._signals.popleft()

    def ingest(self, signal: SecuritySignal) -> PostureState:
        """Store incoming signal and return updated posture at signal.timestamp."""
        self._signals.append(signal)
        return self.evaluate_posture(now=signal.timestamp)

    def evaluate_posture(self, now: Optional[float] = None) -> PostureState:
        """Calculate cumulative risk weight within active window and return PostureState."""
        ts = time.time() if now is None else now
        self._prune_old(ts)

        total_score = sum(self.weights.get(sig.event_type, 10) for sig in self._signals)
        if total_score >= self.lockdown_threshold:
            posture = "LOCKDOWN"
        elif total_score >= self.elevated_threshold:
            posture = "ELEVATED"
        else:
            posture = "NOMINAL"

        return PostureState(
            posture=posture,
            window_score=total_score,
            active_signals=len(self._signals),
            lockdown_active=(posture == "LOCKDOWN"),
        )
