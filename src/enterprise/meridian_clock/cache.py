from collections import OrderedDict


class DeviceWatermarkStore:
    """Bounded LRU store retaining highest verified monotonic sequence numbers per device."""

    def __init__(self, max_devices: int = 128) -> None:
        """Create watermark store capped at max_devices entries."""
        if max_devices <= 0:
            raise ValueError("max_devices must be positive")
        self._max_devices = max_devices
        self._watermarks: OrderedDict[str, int] = OrderedDict()

    def advance(self, device_id: str, sequence_no: int) -> bool:
        """Advance device_id watermark if sequence_no exceeds current stored value."""
        current = self._watermarks.get(device_id, 0)
        if sequence_no <= current:
            return False
        if device_id in self._watermarks:
            self._watermarks.move_to_end(device_id)
        elif len(self._watermarks) >= self._max_devices:
            self._watermarks.popitem(last=False)
        self._watermarks[device_id] = sequence_no
        return True

    def get_watermark(self, device_id: str) -> int:
        """Return highest seen sequence_no for device_id, or 0 if unseen."""
        return self._watermarks.get(device_id, 0)
