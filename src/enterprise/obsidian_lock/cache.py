from collections import OrderedDict


class FencingTokenRegistry:
    """Bounded LRU store verifying that incoming fencing tokens advance monotonically."""

    def __init__(self, max_resources: int = 256) -> None:
        """Initialize bounded watermark registry."""
        if max_resources <= 0:
            raise ValueError("max_resources must be positive")
        self._max_resources = max_resources
        self._highest: OrderedDict[str, int] = OrderedDict()

    def accept_token(self, resource: str, fencing_token: int) -> bool:
        """Accept strictly increasing fencing tokens per resource and reject stale tokens."""
        current = self._highest.get(resource, 0)
        if fencing_token <= current:
            return False
        if resource in self._highest:
            self._highest.move_to_end(resource)
        elif len(self._highest) >= self._max_resources:
            self._highest.popitem(last=False)
        self._highest[resource] = fencing_token
        return True

    def highest_token(self, resource: str) -> int:
        """Return highest accepted fencing token for resource, or 0 if unseen."""
        return self._highest.get(resource, 0)
