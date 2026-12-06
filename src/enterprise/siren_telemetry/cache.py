from typing import Dict


class AlertCooldownCache:
    """Suppresses duplicate alert notifications within a configurable cooldown window."""

    def __init__(self, cooldown_seconds: float = 30.0) -> None:
        """Initialize cooldown cache with suppression window in seconds."""
        self.cooldown_seconds = cooldown_seconds
        self._last_sent: Dict[str, float] = {}

    def should_emit(self, alert_key: str, now: float) -> bool:
        """Return True and record timestamp if alert_key is outside cooldown window."""
        prev = self._last_sent.get(alert_key)
        if prev is not None and (now - prev) < self.cooldown_seconds:
            return False
        self._last_sent[alert_key] = now
        return True
