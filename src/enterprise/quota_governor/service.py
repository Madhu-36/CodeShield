import time
from typing import Dict, Optional, Tuple
from .interfaces import IQuotaGovernor
from .models import QuotaDecision, QuotaPolicy


class QuotaGovernorService(IQuotaGovernor):
    """Deterministic per-principal token-bucket rate limiter preventing runaway loops."""

    def __init__(self, policy: Optional[QuotaPolicy] = None) -> None:
        """Configure bucket capacity and refill rate."""
        self.policy = policy or QuotaPolicy()
        # Maps principal_id -> (current_tokens, last_updated_timestamp)
        self._buckets: Dict[str, Tuple[float, float]] = {}

    def consume(
        self, principal_id: str, cost: float = 1.0, now: Optional[float] = None
    ) -> QuotaDecision:
        """Refill tokens elapsed since last check and consume cost if available."""
        if cost <= 0:
            raise ValueError("cost must be positive")
        ts = time.time() if now is None else now
        key = (principal_id or "default").strip() or "default"

        tokens, last_ts = self._buckets.get(key, (float(self.policy.capacity), ts))
        elapsed = max(0.0, ts - last_ts)
        replenished = min(
            float(self.policy.capacity),
            tokens + elapsed * self.policy.refill_per_second,
        )

        if replenished >= cost:
            remaining = replenished - cost
            self._buckets[key] = (remaining, ts)
            return QuotaDecision(
                principal_id=key,
                allowed=True,
                tokens_remaining=round(remaining, 3),
                retry_after_seconds=0.0,
                reason="Within execution rate budget.",
            )

        self._buckets[key] = (replenished, ts)
        deficit = cost - replenished
        retry_after = (
            round(deficit / self.policy.refill_per_second, 3)
            if self.policy.refill_per_second > 0
            else -1.0
        )
        return QuotaDecision(
            principal_id=key,
            allowed=False,
            tokens_remaining=round(replenished, 3),
            retry_after_seconds=retry_after,
            reason=f"Execution quota exceeded for principal '{key}'.",
        )
