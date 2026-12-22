import time
from typing import Dict, Optional
from .interfaces import IMeridianClock
from .models import ClockPolicy, FreshnessVerdict


class MeridianClockService(IMeridianClock):
    """Enforces skew-bounded timestamps and anti-rollback monotonic sequence watermarks."""

    def __init__(self, policy: Optional[ClockPolicy] = None) -> None:
        """Initialize skew bounds and per-device last-seen sequence counters."""
        self.policy = policy or ClockPolicy()
        self._last_sequence: Dict[str, int] = {}

    def validate_ticket(
        self,
        device_id: str,
        issued_at: float,
        sequence_no: int,
        now: Optional[float] = None,
    ) -> FreshnessVerdict:
        """Reject stale, future-dated, or rolled-back tickets while advancing valid watermarks."""
        ts = time.time() if now is None else now
        dev = (device_id or "").strip()
        if not dev:
            return FreshnessVerdict(
                device_id="",
                accepted=False,
                sequence_no=sequence_no,
                reason="Missing device_id in hardware ticket.",
            )

        if sequence_no <= 0:
            return FreshnessVerdict(
                device_id=dev,
                accepted=False,
                sequence_no=sequence_no,
                reason="Ticket sequence_no must be strictly positive.",
            )

        future_drift = issued_at - ts
        if future_drift > self.policy.max_future_skew_seconds:
            return FreshnessVerdict(
                device_id=dev,
                accepted=False,
                sequence_no=sequence_no,
                reason=f"Ticket timestamp exceeds max future skew ({round(future_drift, 2)}s).",
            )

        age = ts - issued_at
        if age > self.policy.max_past_skew_seconds:
            return FreshnessVerdict(
                device_id=dev,
                accepted=False,
                sequence_no=sequence_no,
                reason=f"Ticket expired beyond max past skew ({round(age, 2)}s).",
            )

        prev_seq = self._last_sequence.get(dev, 0)
        if sequence_no <= prev_seq:
            return FreshnessVerdict(
                device_id=dev,
                accepted=False,
                sequence_no=sequence_no,
                reason=f"Monotonic rollback or replay detected (seq {sequence_no} <= {prev_seq}).",
            )

        self._last_sequence[dev] = sequence_no
        return FreshnessVerdict(
            device_id=dev,
            accepted=True,
            sequence_no=sequence_no,
            reason="Hardware ticket freshness and monotonic sequence verified.",
        )
